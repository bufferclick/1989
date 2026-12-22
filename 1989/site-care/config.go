package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"regexp"
	"time"
)

const project = "modsfor1989"
const authDomain = project + ".firebaseapp.com"
const databaseURL = "https://modsfor1989-default-rtdb.europe-west1.firebasedatabase.app"
const configLimit = 16 << 10

var webKey = regexp.MustCompile(`^AIza[0-9A-Za-z_-]{35}$`)
var webID = regexp.MustCompile(`^1:[0-9]{1,24}:web:[0-9a-fA-F]{6,64}$`)

func publicConfig(r io.Reader) (string, error) {
	b, e := io.ReadAll(io.LimitReader(r, configLimit+1))
	if e != nil || len(b) > configLimit {
		return "", errors.New("Public config is unreadable or too large")
	}
	var m map[string]string
	if json.Unmarshal(bytes.TrimPrefix(b, []byte{0xef, 0xbb, 0xbf}), &m) != nil {
		return "", errors.New("Use a Firebase Web SDK JSON object, not a service-account file or JavaScript")
	}
	allowed := map[string]bool{"apiKey": true, "appId": true, "projectId": true, "authDomain": true, "databaseURL": true, "messagingSenderId": true, "storageBucket": true, "measurementId": true, "region": true}
	for k := range m {
		if !allowed[k] {
			return "", errors.New("Not a public Web config: unexpected field (nothing was copied)")
		}
	}
	if m["projectId"] != project || !webKey.MatchString(m["apiKey"]) || !webID.MatchString(m["appId"]) || (m["authDomain"] != "" && m["authDomain"] != authDomain) || (m["databaseURL"] != "" && m["databaseURL"] != databaseURL && m["databaseURL"] != databaseURL+"/") {
		return "", errors.New("Expected the public web appId, apiKey and projectId for modsfor1989")
	}
	clean := map[string]string{"projectId": project, "databaseURL": databaseURL, "authDomain": authDomain, "region": "europe-west1", "apiKey": m["apiKey"], "appId": m["appId"]}
	j, _ := json.MarshalIndent(clean, "", "  ")
	return fmt.Sprintf("/* Public web-app identifiers only. */\nwindow.ROTO_CONFIG = Object.freeze(%s);\n", j), nil
}
func fromFile(name string) (string, error) {
	f, e := os.Open(name)
	if e != nil {
		return "", errors.New("Cannot open the chosen public config file")
	}
	defer f.Close()
	return publicConfig(f)
}
func discover() (string, error) {
	client := &http.Client{Timeout: 6 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	r, e := client.Get("https://" + authDomain + "/__/firebase/init.json")
	if e != nil {
		return "", errors.New("Public Hosting config unavailable")
	}
	defer r.Body.Close()
	if r.StatusCode != http.StatusOK {
		return "", errors.New("Hosting did not publish a public web config")
	}
	return publicConfig(r.Body)
}
