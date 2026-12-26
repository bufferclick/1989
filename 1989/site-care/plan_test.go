package main

import (
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"testing"
)

func fixture(t *testing.T) (*kit, snapshot) {
	t.Helper()
	k, e := loadKit()
	if e != nil {
		t.Fatal(e)
	}
	s := k.offline()
	s.CanPush = true
	return k, s
}
func TestConservativePlan(t *testing.T) {
	k, s := fixture(t)
	unknown := "uploads/notes.txt"
	s.Files[unknown] = entry{unknown, "blob", "100644", object("mine")}
	p := k.compare(s, "")
	if len(p.Conflicts) != 0 {
		t.Fatal(p.summary())
	}
	after := simulate(s, p)
	if after.Files[unknown] != s.Files[unknown] {
		t.Fatal("lost unrelated work")
	}
	for n := range k.manifest.Guard {
		if s.Files[n] != after.Files[n] {
			t.Fatal(n)
		}
	}
	allowed := map[string]bool{}
	var unlisted []struct{ Slug, Sha256, Filename string }
	if err := json.Unmarshal([]byte(k.files["web/src/unlisted.json"]), &unlisted); err != nil {
		t.Fatal(err)
	}
	for _, row := range unlisted {
		for _, n := range []string{"art/" + row.Slug + ".svg", "web/public/art/" + row.Slug + ".svg", "mods/" + row.Slug + "/index.html", "packs/" + row.Sha256 + "/" + row.Filename} {
			allowed[n] = true
		}
	}
	for _, n := range k.manifest.Retire {
		if _, ok := after.Files[n]; ok || !(allowed[n] || strings.HasPrefix(n, "assets/") || n == "downloads/Legacy-Granny.roto" || n == "art/pocket-menu.svg" || n == "web/public/art/pocket-menu.svg" || n == "mods/pocket-menu/index.html" || (n == "mods-src/legacy-granny/roto.json" || n == "mods-src/legacy-granny/overlay/menu/subtitle.txt")) {
			t.Fatal("expected only retired site chunks and the audited catalogue retirements", n)
		}
	}
	for _, n := range []string{"public-config.js", "web/public/public-config.js", "functions/grant-buffer.js", "database.rules.json"} {
		if k.files[n] == "" || after.Files[n].SHA != object(k.files[n]) {
			t.Fatal("GitHub account update missing", n)
		}
	}
	if _, ok := after.Files["compiler/main.go"]; !ok {
		t.Fatal("compiler source lost")
	}
	again := k.compare(after, "")
	if len(again.Changes)+len(again.Conflicts) != 0 {
		t.Fatal(again.summary())
	}
}
func TestRefuseChangedOrSpecialPaths(t *testing.T) {
	k, _ := fixture(t)
	for _, n := range append([]string{"web/src/app.js", "downloads/roto-mod-compiler.exe", "index.html"}, k.manifest.Retire...) {
		_, s := fixture(t)
		x := s.Files[n]
		x.SHA = object("new upstream work")
		s.Files[n] = x
		p := k.compare(s, "")
		if len(p.Conflicts) == 0 {
			t.Fatal(n)
		}
	}
	k, s := fixture(t)
	s.Files["web"] = entry{"web", "blob", "120000", object("link")}
	if len(k.compare(s, "").Conflicts) == 0 {
		t.Fatal("symlink parent")
	}
}
func TestSupersededChunkMustStillMatchAudit(t *testing.T) {
	k, s := fixture(t)
	path := "assets/account-TESTONLY.js"
	digest := object("old chunk fixture")
	k.audit.Files[path] = digest
	k.manifest.Retire = append(k.manifest.Retire, path)
	s.Files[path] = entry{path, "blob", "100644", digest}
	p := k.compare(s, "")
	if len(p.Conflicts) != 0 {
		t.Fatal(p.Conflicts)
	}
	if _, ok := simulate(s, p).Files[path]; ok {
		t.Fatal("obsolete chunk not removed")
	}
	s.Files[path] = entry{path, "blob", "100644", object("user edit")}
	if k.compare(s, "").approval() != "" || len(k.compare(s, "").Conflicts) == 0 {
		t.Fatal("edited chunk eligible for removal")
	}
}
func TestPublicConfig(t *testing.T) {
	key := "AIza" + strings.Repeat("a", 35)
	base := fmt.Sprintf(`{"projectId":"modsfor1989","apiKey":"%s","appId":"1:123:web:abcdef12"}`, key)
	for _, bad := range []string{`{"type":"service_account","private_key":"unused"}`, strings.Replace(base, "modsfor1989", "other", 1), strings.Replace(base, "}", `,"authDomain":"elsewhere.example"}`, 1), strings.Replace(base, "}", `,"password":"unused"}`, 1)} {
		if _, e := publicConfig(strings.NewReader(bad)); e == nil {
			t.Fatal("should reject")
		}
	}
	cfg, e := publicConfig(strings.NewReader(base))
	if e != nil || !strings.Contains(cfg, databaseURL) {
		t.Fatal(e)
	}
	k, s := fixture(t)
	p := k.compare(s, cfg)
	next := simulate(s, p)
	if next.Files["public-config.js"].SHA != object(cfg) || next.Files["web/public/public-config.js"].SHA != object(cfg) {
		t.Fatal("public config not synchronized")
	}
	again := k.compare(next, "")
	if len(again.Changes)+len(again.Conflicts) > 0 || !again.PreservedConfig {
		t.Fatal("custom config not preserved")
	}
}

// No network, credentials or local Git mutations. Model just the GitHub endpoints used by the operator.
type fakeHub struct {
	base               string
	heads, writes, prs int
	raced              bool
	requests           []string
}

func (g *fakeHub) head() (string, error) {
	g.heads++
	if g.raced && g.heads >= 2 {
		return strings.Repeat("f", 40), nil
	}
	return g.base, nil
}
func (g *fakeHub) api(m, p string, in, out any) error {
	g.requests = append(g.requests, m+" "+p)
	if m == "GET" && (strings.HasPrefix(p, "/pulls?") || strings.HasPrefix(p, "/git/matching-refs/")) {
		return json.Unmarshal([]byte(`[]`), out)
	}
	if m != "POST" {
		return errors.New("unexpected method")
	}
	g.writes++
	switch p {
	case "/git/blobs":
		data := in.(map[string]string)
		if data["encoding"] == "utf-8" {
			return json.Unmarshal([]byte(`{"sha":"`+object(data["content"])+`"}`), out)
		}
		if data["encoding"] != "base64" {
			return errors.New("expected exact pack bytes")
		}
		raw, e := base64.StdEncoding.DecodeString(data["content"])
		if e != nil {
			return e
		}
		return json.Unmarshal([]byte(`{"sha":"`+object(string(raw))+`"}`), out)
	case "/git/trees", "/git/commits":
		return json.Unmarshal([]byte(`{"sha":"1234567890123456789012345678901234567890"}`), out)
	case "/git/refs":
		if in.(map[string]string)["ref"] != "refs/heads/arena/8537d727-captest" {
			return errors.New("wrong destination")
		}
		return nil
	}
	return errors.New("unexpected path")
}
func (g *fakeHub) openPR(branch, body string) (string, error) {
	g.prs++
	return "https://github.com/" + repo + "/pull/1", nil
}
func TestReviewOnlyAndRace(t *testing.T) {
	k, s := fixture(t)
	k.files["app.js"] += "\n// test fixture\n"
	p := k.compare(s, "")
	g := fakeHub{base: s.Head}
	stored := map[string]bool{}
	for _, c := range p.Changes {
		if (packPath.MatchString(c.Path) || len(c.Content) > 400000) && c.Kind != "remove" {
			stored[contentID(c.Path, c.Content)] = true
		}
	}
	u, e := propose(&g, s, p)
	if e != nil || !prURL.MatchString(u) || g.writes != 3+len(stored) || g.prs != 1 {
		t.Fatal(u, e, g)
	}
	g = fakeHub{base: s.Head, raced: true}
	_, e = propose(&g, s, p)
	if e == nil || g.writes != 2+len(stored) || g.prs != 0 {
		t.Fatal("stale plan reached ref creation")
	}
	g = fakeHub{base: strings.Repeat("1", 40)}
	_, e = propose(&g, s, p)
	if e == nil || g.writes != 0 {
		t.Fatal("ignored initial mismatch")
	}
	s.CanPush = false
	_, e = propose(&g, s, p)
	if e == nil {
		t.Fatal("ignored permissions")
	}
}

func TestExactActionsApproval(t *testing.T) {
	k, s := fixture(t)
	k.files["app.js"] += "\n// test fixture\n"
	p := k.compare(s, "")
	code := p.approval()
	if !strings.HasPrefix(code, "OPEN WEBSITE PR ") || code != k.compare(s, "").approval() {
		t.Fatal("missing/stability of approval")
	}
	for _, mutation := range []func(*plan){
		func(q *plan) { q.Head = strings.Repeat("9", 40) },
		func(q *plan) { q.Changes[0].Content += "!" },
		func(q *plan) { q.Changes[0].Mode = "120000" },
		func(q *plan) { q.Changes[0].Path += ".other" },
		func(q *plan) { q.Changes[0].Kind = "remove" },
		func(q *plan) { q.Changes = nil },
		func(q *plan) { q.Conflicts = []string{"user edit"} },
	} {
		q := p
		q.Changes = append([]change{}, p.Changes...)
		mutation(&q)
		g := &fakeHub{base: s.Head}
		if _, err := proposeApproved(g, s, q, code); err == nil || g.writes != 0 || g.prs != 0 {
			t.Fatal("changed plan accepted")
		}
	}
	g := &fakeHub{base: s.Head}
	if _, err := proposeApproved(g, s, p, code); err != nil || g.prs != 1 {
		t.Fatal("exact plan was not proposed", err)
	}
}

type mergedHub struct {
	fakeHub
	old, status string
	advanced    bool
}

func (g *mergedHub) api(m, p string, in, out any) error {
	if m == "GET" && strings.HasPrefix(p, "/git/matching-refs/") {
		return json.Unmarshal([]byte(`[{"ref":"refs/heads/arena/8537d727-captest","object":{"sha":"`+g.old+`"}}]`), out)
	}
	if m == "GET" && p == "/git/commits/"+g.old {
		return json.Unmarshal([]byte(`{"tree":{"sha":"`+g.old+`"},"parents":[]}`), out)
	}
	if m == "GET" && p == "/compare/"+g.old+"..."+g.base {
		return json.Unmarshal([]byte(`{"status":"`+g.status+`","merge_base_commit":{"sha":"`+g.old+`"}}`), out)
	}
	if m == "PATCH" && p == "/git/refs/heads/arena/8537d727-captest" {
		if in.(map[string]any)["force"] != false {
			return errors.New("forced write")
		}
		g.advanced = true
		return nil
	}
	return g.fakeHub.api(m, p, in, out)
}
func TestAdvanceOnlyIntegratedReviewRef(t *testing.T) {
	k, s := fixture(t)
	k.files["app.js"] += "\n// updated fixture\n"
	p := k.compare(s, "")
	for _, status := range []string{"ahead", "identical", "behind", "diverged"} {
		g := mergedHub{fakeHub: fakeHub{base: s.Head}, old: strings.Repeat("b", 40), status: status}
		_, e := propose(&g, s, p)
		ok := status == "ahead" || status == "identical"
		if (e == nil) != ok || g.advanced != ok || (g.prs == 1) != ok {
			t.Fatal(status, e)
		}
	}
}
