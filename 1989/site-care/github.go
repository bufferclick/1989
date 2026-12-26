package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"regexp"
	"strings"
	"time"
)

const apiRepo = "repos/" + repo

var prURL = regexp.MustCompile(`^https://github\.com/bufferclick/1989roto/pull/[1-9][0-9]*$`)

type ghClient struct{ exe string }

func (g ghClient) cmd(args []string, in []byte) ([]byte, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, g.exe, args...)
	cmd.Stdin = bytes.NewReader(in)
	for _, v := range os.Environ() {
		k := strings.ToUpper(strings.SplitN(v, "=", 2)[0])
		if k != "GH_DEBUG" && k != "GH_HOST" && k != "GH_PROMPT_DISABLED" && k != "GH_REPO" {
			cmd.Env = append(cmd.Env, v)
		}
	}
	cmd.Env = append(cmd.Env, "GH_PROMPT_DISABLED=1", "GH_HOST=github.com")
	var errout bytes.Buffer
	cmd.Stderr = &errout
	pipe, e := cmd.StdoutPipe()
	if e != nil {
		return nil, e
	}
	if cmd.Start() != nil {
		return nil, errors.New("Could not start GitHub CLI")
	}
	const limit = 4 << 20
	b, e := io.ReadAll(io.LimitReader(pipe, limit+1))
	if len(b) > limit {
		cmd.Process.Kill()
	}
	end := cmd.Wait()
	if e != nil || len(b) > limit {
		return nil, errors.New("GitHub response too large or incomplete")
	}
	if end != nil {
		s := strings.ToLower(errout.String())
		if strings.Contains(s, "auth login") || strings.Contains(s, "401") || strings.Contains(s, "bad credentials") {
			if os.Getenv("GITHUB_ACTIONS") == "true" {
				return nil, errors.New("GitHub rejected the workflow credential. Check token expiry and selected repository in Settings; do not paste the token into logs")
			}
			return nil, errors.New("GitHub CLI needs sign-in. On your PC use: gh auth login --hostname github.com --web")
		}
		if strings.Contains(s, "403") {
			return nil, errors.New("GitHub denied access. Check your account's repository and Pages permissions; no protection was bypassed")
		}
		return nil, errors.New("GitHub did not confirm the operation. Check connectivity and the repository before retrying")
	}
	return b, nil
}
func (g ghClient) api(method, endpoint string, in, out any) error {
	args := []string{"api", "--hostname", "github.com", "--method", method, apiRepo + endpoint}
	var b []byte
	var e error
	if in != nil {
		if b, e = json.Marshal(in); e != nil {
			return e
		}
		args = append(args, "--input", "-")
	}
	b, e = g.cmd(args, b)
	if e != nil {
		return e
	}
	if out != nil && json.Unmarshal(b, out) != nil {
		return errors.New("Unexpected GitHub response")
	}
	return nil
}

type gitRef struct {
	Object struct{ SHA string }
	Ref    string
}
type commit struct {
	SHA     string
	Tree    struct{ SHA string }
	Parents []struct{ SHA string }
}

func (g ghClient) head() (string, error) {
	var r gitRef
	e := g.api("GET", "/git/ref/heads/main", nil, &r)
	if e != nil {
		return "", e
	}
	if !oidRE.MatchString(r.Object.SHA) {
		return "", errors.New("Invalid main ref")
	}
	return r.Object.SHA, nil
}
func (g ghClient) inspect() (snapshot, error) {
	var s snapshot
	var r struct {
		Full        string `json:"full_name"`
		Default     string `json:"default_branch"`
		Archived    bool
		Permissions struct{ Push bool }
	}
	if e := g.api("GET", "", nil, &r); e != nil {
		return s, e
	}
	if r.Full != repo || r.Default != "main" || r.Archived {
		return s, errors.New("Expected active bufferclick/1989roto with main as default")
	}
	s.CanPush = r.Permissions.Push
	var pages struct {
		Build  string `json:"build_type"`
		Cname  string
		Source struct{ Branch, Path string }
	}
	if e := g.api("GET", "/pages", nil, &pages); e != nil {
		return s, e
	}
	if pages.Source.Branch != "main" || pages.Source.Path != "/" || pages.Build != "legacy" || pages.Cname != "1989.ro.to" {
		return s, errors.New("Pages no longer serves main:/ at 1989.ro.to. Review the new deployment instead")
	}
	h, e := g.head()
	if e != nil {
		return s, e
	}
	s.Head = h
	var c commit
	if e = g.api("GET", "/git/commits/"+h, nil, &c); e != nil {
		return s, e
	}
	s.Tree = c.Tree.SHA
	if !oidRE.MatchString(s.Tree) {
		return s, errors.New("Invalid tree id")
	}
	var t struct {
		Truncated bool
		Tree      []entry
		SHA       string
	}
	if e = g.api("GET", "/git/trees/"+s.Tree+"?recursive=1", nil, &t); e != nil {
		return s, e
	}
	if t.Truncated || t.SHA != s.Tree || len(t.Tree) > 10000 {
		return s, errors.New("Incomplete repository tree; refusing to plan")
	}
	s.Files = map[string]entry{}
	for _, x := range t.Tree {
		s.Files[x.Path] = x
	}
	return s, nil
}

// Isolate creation of review-only Git objects so it can be exercised with an in-memory GitHub in tests.
type service interface {
	head() (string, error)
	api(method, endpoint string, in, out any) error
	openPR(branch, body string) (string, error)
}

func (g ghClient) openPR(branch, body string) (string, error) {
	b, e := g.cmd([]string{"pr", "create", "--repo", "github.com/" + repo, "--base", "main", "--head", branch, "--title", "Update the 1989.ro.to website repository", "--body", body}, nil)
	if e != nil {
		return "", fmt.Errorf("review branch %s is available; open its PR on GitHub. %w", branch, e)
	}
	url := strings.TrimSpace(string(b))
	if !prURL.MatchString(url) {
		return "", errors.New("Check the repository's PR list for the result")
	}
	return url, nil
}
func proposeApproved(g service, s snapshot, p plan, approval string) (string, error) {
	if approval == "" || approval != p.approval() {
		return "", errors.New("The approved plan does not match the current base and changes. Review a fresh preview; nothing was written")
	}
	return propose(g, s, p)
}

func propose(g service, s snapshot, p plan) (string, error) {
	if !s.CanPush || !oidRE.MatchString(p.Head) || !oidRE.MatchString(s.Tree) || s.Head != p.Head || len(p.Conflicts) != 0 || len(p.Changes) == 0 {
		return "", errors.New("No eligible, reviewed changes")
	}
	unchanged := func() error {
		h, e := g.head()
		if e != nil {
			return e
		}
		if h != p.Head {
			return errors.New("main changed after preview; restart to review a fresh plan")
		}
		return nil
	}
	if e := unchanged(); e != nil {
		return "", e
	}
	rows := make([]map[string]any, 0, len(p.Changes))
	stored := map[string]bool{}
	for _, c := range p.Changes {
		row := map[string]any{"path": c.Path, "mode": c.Mode, "type": "blob"}
		if c.Kind == "remove" {
			row["sha"] = nil
		} else if strings.HasPrefix(c.Path, "packs/") || len(c.Content) > 400000 {
			// The TXT and its compatibility URLs are byte-identical. Avoid repeating
			// megabytes of text in one Git trees request. All blob IDs are read back.
			want := contentID(c.Path, c.Content)
			if want == "" {
				return "", errors.New("Invalid reviewed blob")
			}
			if !stored[want] {
				encoding := "utf-8"
				if strings.HasPrefix(c.Path, "packs/") {
					encoding = "base64"
				}
				var b struct{ SHA string }
				if err := g.api("POST", "/git/blobs", map[string]string{"encoding": encoding, "content": c.Content}, &b); err != nil {
					return "", err
				}
				if b.SHA != want {
					return "", errors.New("GitHub stored different bytes")
				}
				stored[want] = true
			}
			row["sha"] = want
		} else {
			row["content"] = c.Content
		}
		rows = append(rows, row)
	}
	var t struct{ SHA string }
	if e := g.api("POST", "/git/trees", map[string]any{"base_tree": s.Tree, "tree": rows}, &t); e != nil {
		return "", e
	}
	if !oidRE.MatchString(t.SHA) {
		return "", errors.New("Invalid proposed tree")
	}
	// Keep the downstream PR on the same named working branch as the source.
	// verifyReview below refuses collisions and never force-updates an existing ref.
	branch := "arena/8537d727-captest"
	var pulls []struct {
		URL  string `json:"html_url"`
		Head struct {
			Ref, SHA string
			Repo     struct {
				Full string `json:"full_name"`
			}
		}
	}
	if e := g.api("GET", "/pulls?state=open&base=main&head=bufferclick:"+branch, nil, &pulls); e != nil {
		return "", e
	}
	verifyReview := func(id string) error {
		if !oidRE.MatchString(id) {
			return errors.New("Invalid review ref")
		}
		var c commit
		if e := g.api("GET", "/git/commits/"+id, nil, &c); e != nil {
			return e
		}
		if c.Tree.SHA != t.SHA || len(c.Parents) != 1 || c.Parents[0].SHA != p.Head {
			return errors.New("Review branch changed; existing work will not be overwritten or recommended")
		}
		return nil
	}
	for _, v := range pulls {
		if v.Head.Ref == branch && v.Head.Repo.Full == repo && prURL.MatchString(v.URL) {
			if e := verifyReview(v.Head.SHA); e != nil {
				return "", e
			}
			return v.URL, nil
		}
	}
	var refs []gitRef
	if e := g.api("GET", "/git/matching-refs/heads/"+branch, nil, &refs); e != nil {
		return "", e
	}
	found, merged := false, false
	for _, r := range refs {
		if r.Ref != "refs/heads/"+branch {
			continue
		}
		if e := verifyReview(r.Object.SHA); e != nil {
			// A merged review ref may remain. Only fast-forward it if its precise tip is
			// already in the approved main history. A changed/open/divergent review is never replaced.
			if len(pulls) != 0 || !oidRE.MatchString(r.Object.SHA) {
				return "", e
			}
			var ancestry struct {
				Status    string
				MergeBase struct{ SHA string } `json:"merge_base_commit"`
			}
			if err := g.api("GET", "/compare/"+r.Object.SHA+"..."+p.Head, nil, &ancestry); err != nil {
				return "", err
			}
			if ancestry.MergeBase.SHA != r.Object.SHA || (ancestry.Status != "ahead" && ancestry.Status != "identical") {
				return "", e
			}
			merged = true
			continue
		}
		found = true
	}
	if !found {
		var c commit
		if e := g.api("POST", "/git/commits", map[string]any{"message": "Apply the reviewed 1989.ro.to repository update", "tree": t.SHA, "parents": []string{p.Head}}, &c); e != nil {
			return "", e
		}
		if !oidRE.MatchString(c.SHA) {
			return "", errors.New("Invalid review commit")
		}
		if e := unchanged(); e != nil {
			return "", e
		}
		if merged {
			if e := g.api("PATCH", "/git/refs/heads/"+branch, map[string]any{"force": false, "sha": c.SHA}, nil); e != nil {
				return "", e
			}
		} else if e := g.api("POST", "/git/refs", map[string]string{"ref": "refs/heads/" + branch, "sha": c.SHA}, nil); e != nil {
			return "", e
		}
	}
	if e := unchanged(); e != nil {
		return "", e
	}
	return g.openPR(branch, "Reviewed against `"+p.Head+"`: "+p.summary()+".\n\nOnly the reviewed site files change; unrelated work and the existing downloads are retained. Review the diff before merging. GitHub Pages still serves main:/ at 1989.ro.to. No Firebase configuration, database rules, roles or Functions are deployed by opening or merging this PR.")
}
