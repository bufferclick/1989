package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"os/exec"
	"strings"
)

func simulate(s snapshot, p plan) snapshot {
	out := s
	out.Files = map[string]entry{}
	for n, v := range s.Files {
		out.Files[n] = v
	}
	for _, c := range p.Changes {
		if c.Kind == "remove" {
			delete(out.Files, c.Path)
		} else {
			out.Files[c.Path] = entry{c.Path, "blob", c.Mode, object(c.Content)}
		}
	}
	return out
}
func line(r *bufio.Reader) (string, error) {
	s, e := r.ReadString('\n')
	if len(s) > 4096 {
		return "", errors.New("Input too long")
	}
	if e != nil && !(e == io.EOF && s != "") {
		return "", e
	}
	return strings.TrimSpace(s), nil
}
func run(reader *bufio.Reader) error {
	readonly := flag.Bool("plan", false, "read the actual GitHub tree and show changes only")
	offline := flag.Bool("inventory", false, "show the inspected snapshot plan offline")
	self := flag.Bool("self-test", false, "verify the embedded update and simulate applying it twice offline")
	configPath := flag.String("firebase-config", "", "path to public Firebase Web SDK JSON, never service credentials")
	flag.Parse()
	if flag.NArg() != 0 {
		return errors.New("Unexpected arguments. Use -help")
	}
	fmt.Printf("1989 Site Care %s | %s | Windows x64 operator utility\n", edition, repo)
	fmt.Println("No direct write to main. No auto-merge. No Firebase admin access.")
	k, e := loadKit()
	if e != nil {
		return e
	}
	cfg := ""
	if *configPath != "" {
		cfg, e = fromFile(*configPath)
		if e != nil {
			return e
		}
	}
	if *self || *offline {
		s := k.offline()
		p := k.compare(s, cfg)
		p.show(os.Stdout)
		if len(p.Conflicts) > 0 {
			return errors.New("Snapshot conflict")
		}
		if *self {
			again := k.compare(simulate(s, p), cfg)
			if len(again.Changes)+len(again.Conflicts) != 0 {
				return errors.New("Second pass is not a no-op")
			}
			fmt.Println("Embedded manifest and idempotence OK. No network access.")
		}
		return nil
	}
	exe, e := exec.LookPath("gh")
	if e != nil {
		return errors.New("Install GitHub CLI from https://cli.github.com and sign in on this PC with gh auth login --hostname github.com --web. Then run Site Care again. Use --inventory for an offline plan")
	}
	g := ghClient{exe}
	fmt.Println("Reading GitHub repository and Pages settings (no writes)...")
	s, e := g.inspect()
	if e != nil {
		return e
	}
	if cfg == "" && !*readonly && s.Files["public-config.js"].SHA == k.audit.Files["public-config.js"] {
		fmt.Println("The inspected site has no Firebase web config. Enter a path to public Web SDK JSON, SETUP to enter the two public app values, DISCOVER to try the project's public Hosting config, or Enter for cleanup only.")
		for {
			answer, err := line(reader)
			if err != nil {
				return err
			}
			if answer == "" {
				break
			}
			switch strings.ToUpper(answer) {
			case "DISCOVER":
				cfg, e = discover()
			case "SETUP":
				fmt.Println("Firebase Console > modsfor1989 > Project settings > Your apps > Web. These values are public. Never enter a password, GitHub token or private key.")
				fmt.Print("Web apiKey (AIza...): ")
				key, err := line(reader)
				if err != nil {
					return err
				}
				fmt.Print("Web appId (1:...:web:...): ")
				id, err := line(reader)
				if err != nil {
					return err
				}
				b, _ := json.Marshal(map[string]string{"apiKey": key, "appId": id, "projectId": project})
				cfg, e = publicConfig(strings.NewReader(string(b)))
			default:
				cfg, e = fromFile(strings.Trim(answer, "\""))
			}
			if e == nil {
				break
			}
			fmt.Fprintln(os.Stderr, e)
			fmt.Println("Try SETUP, a public JSON path, or Enter to skip. Nothing has been written.")
		}
	}
	p := k.compare(s, cfg)
	p.show(os.Stdout)
	if len(p.Conflicts) > 0 {
		return errors.New("Plan blocked. No repository changes made. Review the changed files rather than forcing this update")
	}
	if cfg == "" && !p.PreservedConfig {
		fmt.Println("No public Firebase config supplied: signup will remain unavailable until the owner configures it.")
	} else {
		fmt.Println("Firebase config present. Enable Email/Password, authorize 1989.ro.to and deploy the rules/hooks for modsfor1989. No deployment is performed here.")
	}
	if len(p.Changes) == 0 {
		fmt.Println("Already up to date. Nothing to publish.")
		return nil
	}
	if *readonly {
		fmt.Println("Preview only. No GitHub writes.")
		return nil
	}
	if !s.CanPush {
		return errors.New("Preview complete, but the active GitHub account lacks write access")
	}
	phrase := "OPEN PR " + s.Head[:8]
	fmt.Printf("\nTo create a review branch and PR for exactly this plan, type %s. Enter cancels: ", phrase)
	answer, e := line(reader)
	if e != nil || answer != phrase {
		fmt.Println("Cancelled. No writes.")
		return nil
	}
	url, e := propose(g, s, p)
	if e != nil {
		return e
	}
	fmt.Println("\nReview on GitHub:", url)
	fmt.Println("Nothing changes on main until you review and merge. To undo a merged PR, use GitHub's Revert on that PR.")
	return nil
}
func main() {
	in := bufio.NewReader(os.Stdin)
	e := run(in)
	if e != nil {
		fmt.Fprintln(os.Stderr, "Site Care:", e)
	}
	if len(os.Args) == 1 {
		if st, err := os.Stdin.Stat(); err == nil && st.Mode()&os.ModeCharDevice != 0 {
			fmt.Print("Press Enter to close.")
			_, _ = in.ReadString('\n')
		}
	}
	if e != nil {
		os.Exit(1)
	}
}
