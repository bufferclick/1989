// 1989 Site Care: a review-only maintenance tool for exactly one GitHub repository.
package main

import (
	"archive/zip"
	"bytes"
	"crypto/sha1" // Git object identifiers, not a trust decision
	"crypto/sha256"
	_ "embed"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"path"
	"regexp"
	"sort"
	"strings"
	"unicode/utf8"
)

const repo = "bufferclick/1989roto"
const edition = "26.6.2"

//go:embed inventory.json
var audited []byte

//go:embed payload.zip
var packed []byte
var oidRE = regexp.MustCompile(`^[0-9a-f]{40}$`)
var safeName = regexp.MustCompile(`^[A-Za-z0-9._/-]+$`)

type inventory struct {
	Repository, Branch, Commit, Tree string
	Files                            map[string]string
}
type manifest struct {
	Retire       []string
	Guard, Files map[string]string
}
type kit struct {
	audit    inventory
	manifest manifest
	files    map[string]string
}
type entry struct{ Path, Type, Mode, SHA string }
type snapshot struct {
	Head, Tree string
	Files      map[string]entry
	CanPush    bool
}
type change struct{ Path, Kind, Mode, Content string }
type plan struct {
	Head            string
	Changes         []change
	Conflicts       []string
	PreservedConfig bool
	Kept            int
}

func object(text string) string {
	return fmt.Sprintf("%x", sha1.Sum([]byte(fmt.Sprintf("blob %d\x00%s", len(text), text))))
}

var packPath = regexp.MustCompile(`^packs/([0-9a-f]{64})/[A-Za-z0-9-]{1,80}\.roto$`)

// Transport remains UTF-8 text; ONLY digest-addressed release packs are decoded.
func contentID(name, data string) string {
	if !strings.HasPrefix(name, "packs/") {
		return object(data)
	}
	parts := packPath.FindStringSubmatch(name)
	if parts == nil {
		return ""
	}
	raw, err := base64.StdEncoding.Strict().DecodeString(data)
	if err != nil || len(raw) > 400000 || !bytes.HasPrefix(raw, []byte("PK\x03\x04")) || fmt.Sprintf("%x", sha256.Sum256(raw)) != parts[1] || base64.StdEncoding.EncodeToString(raw) != data {
		return ""
	}
	return object(string(raw))
}
func safePath(s string) bool {
	return safeName.MatchString(s) && len(s) <= 220 && path.Clean(s) == s && !strings.HasPrefix(s, "/") && s != "." && s != ".." && !strings.HasPrefix(s, "../") && !strings.Contains("/"+strings.ToLower(s)+"/", "/.git/") && !strings.HasPrefix(strings.ToLower(s), ".github/")
}
func entryLimit(name string) int64 {
	switch name {
	case "web/handbook/source-volume.json", "guide/1989-guide.txt", "guide/authoring/offline-guide.txt", "guide/ai/author-prompt.txt", "roto-mod-instructions.readme":
		return 2500000
	}
	return 600000
}
func loadKit() (*kit, error) {
	k := &kit{files: map[string]string{}}
	if json.Unmarshal(audited, &k.audit) != nil || k.audit.Repository != repo || k.audit.Branch != "main" || !oidRE.MatchString(k.audit.Commit) {
		return nil, errors.New("Invalid built-in inventory")
	}
	z, e := zip.NewReader(bytes.NewReader(packed), int64(len(packed)))
	if e != nil {
		return nil, e
	}
	seen := map[string]bool{}
	for _, f := range z.File {
		if seen[f.Name] || !safePath(f.Name) || f.UncompressedSize64 > uint64(entryLimit(f.Name)) {
			return nil, errors.New("Invalid embedded path")
		}
		seen[f.Name] = true
		r, e := f.Open()
		if e != nil {
			return nil, e
		}
		b, e := io.ReadAll(io.LimitReader(r, entryLimit(f.Name)+1))
		r.Close()
		if e != nil || !utf8.Valid(b) || bytes.IndexByte(b, 0) >= 0 {
			return nil, errors.New("Invalid embedded text")
		}
		if f.Name == "manifest.json" {
			if e = json.Unmarshal(b, &k.manifest); e != nil {
				return nil, e
			}
		} else {
			k.files[f.Name] = string(b)
		}
	}
	if len(k.files) != len(k.manifest.Files) || len(k.files) == 0 {
		return nil, errors.New("Incomplete embedded update")
	}
	for n, b := range k.files {
		if fmt.Sprintf("%x", sha256.Sum256([]byte(b))) != k.manifest.Files[n] || contentID(n, b) == "" {
			return nil, fmt.Errorf("Payload mismatch for %s", n)
		}
	}
	for _, n := range k.manifest.Retire {
		_, managed := k.files[n]
		if !safePath(n) || !oidRE.MatchString(k.audit.Files[n]) || managed || k.manifest.Guard[n] != "" {
			return nil, errors.New("Retirement is not in the audited inventory")
		}
	}
	for n, oid := range k.manifest.Guard {
		if !safePath(n) || oid != k.audit.Files[n] || !oidRE.MatchString(oid) {
			return nil, errors.New("Invalid preservation guard")
		}
	}
	return k, nil
}
func (k *kit) offline() snapshot {
	s := snapshot{k.audit.Commit, k.audit.Tree, map[string]entry{}, false}
	for n, id := range k.audit.Files {
		s.Files[n] = entry{n, "blob", "100644", id}
	}
	return s
}
func regular(e entry) bool {
	return e.Type == "blob" && (e.Mode == "100644" || e.Mode == "100755") && oidRE.MatchString(e.SHA)
}
func (k *kit) compare(s snapshot, configJS string) plan {
	p := plan{Head: s.Head}
	touch := map[string]bool{}
	conflict := func(n, why string) { p.Conflicts = append(p.Conflicts, n+": "+why) }
	for n, id := range k.manifest.Guard {
		e := s.Files[n]
		if !regular(e) || e.SHA != id {
			conflict(n, "protected release input missing or changed; refusing this edition")
		}
	}
	for _, n := range k.manifest.Retire {
		e, ok := s.Files[n]
		if !ok {
			continue
		}
		if !regular(e) || e.SHA != k.audit.Files[n] {
			conflict(n, "changed since inspection; will NOT delete")
			continue
		}
		p.Changes = append(p.Changes, change{n, "remove", e.Mode, ""})
		touch[n] = true
	}
	for n, data := range k.files {
		cfg := n == "public-config.js" || n == "web/public/public-config.js"
		if cfg && configJS != "" {
			data = configJS
		}
		for parent := path.Dir(n); parent != "."; parent = path.Dir(parent) {
			if e, ok := s.Files[parent]; ok && e.Type != "tree" {
				conflict(n, "parent is not a directory")
			}
		}
		e, exists := s.Files[n]
		base := k.audit.Files[n]
		mode := "100644"
		if n == "ops/bufferclick-role.sh" || n == "ops/profile-setup.sh" {
			mode = "100755"
		} // Preserve the known entry point when adding it.
		kind := "add"
		if exists {
			if !regular(e) {
				conflict(n, "not a regular file")
				continue
			}
			mode = e.Mode
			if e.SHA == contentID(n, data) {
				continue
			}
			if e.SHA != base {
				if cfg && configJS == "" && s.Files["public-config.js"].SHA == s.Files["web/public/public-config.js"].SHA {
					p.PreservedConfig = true
					continue
				}
				conflict(n, "different from audited and proposed content; will NOT overwrite")
				continue
			}
			kind = "update"
		} else if base != "" {
			conflict(n, "was removed after inspection; will NOT silently restore")
			continue
		}
		p.Changes = append(p.Changes, change{n, kind, mode, data})
		touch[n] = true
	}
	for n, e := range s.Files {
		if e.Type != "tree" && !touch[n] {
			p.Kept++
		}
	}
	sort.Slice(p.Changes, func(i, j int) bool { return p.Changes[i].Path < p.Changes[j].Path })
	sort.Strings(p.Conflicts)
	return p
}
func (p plan) summary() string {
	counts := map[string]int{}
	for _, c := range p.Changes {
		counts[c.Kind]++
	}
	return fmt.Sprintf("%d add, %d update, %d remove, %d untouched; %d conflicts", counts["add"], counts["update"], counts["remove"], p.Kept, len(p.Conflicts))
}

// Bind an Actions approval to one destination, its full base commit and every sorted
// path, operation, Git mode and byte of proposed content. This is a public plan ID,
// not a password. The trusted owner-only push is the authorization.
func (p plan) approval() string {
	if !oidRE.MatchString(p.Head) || len(p.Conflicts) != 0 || len(p.Changes) == 0 {
		return ""
	}
	b, err := json.Marshal(struct {
		Repository, Branch, Head string
		Changes                  []change
	}{repo, "main", p.Head, p.Changes})
	if err != nil {
		return ""
	}
	return fmt.Sprintf("OPEN WEBSITE PR %x", sha256.Sum256(b))
}

func (p plan) show(w io.Writer) {
	fmt.Fprintf(w, "\n%s:main @ %s\n", repo, p.Head)
	for _, c := range p.Changes {
		fmt.Fprintf(w, "  %-7s %s\n", c.Kind, c.Path)
	}
	for _, c := range p.Conflicts {
		fmt.Fprintf(w, "  BLOCKED %s\n", c)
	}
	fmt.Fprintln(w, p.summary())
	if p.PreservedConfig {
		fmt.Fprintln(w, "Existing matching public config files preserved (not validated here).")
	}
}
