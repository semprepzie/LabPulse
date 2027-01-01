package main

import (
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strings"
)

type lanProfile struct{ Server, Certificate string }

func loadProfile(path string) (lanProfile, error) {
	var p lanProfile
	invalid := errors.New("Choose a LabPulse LAN profile from your instructor")
	info, e := os.Stat(path)
	if e != nil || !info.Mode().IsRegular() || info.Size() > 16384 {
		return p, invalid
	}
	raw, e := os.ReadFile(path)
	if e != nil || json.Unmarshal(raw, &p) != nil {
		return p, invalid
	}
	u, e := url.Parse(p.Server)
	if e != nil || u.Scheme != "https" || u.User != nil || u.Host == "" || u.Port() == "" || u.Path != "" || u.Fragment != "" || u.RawQuery != "" {
		return p, invalid
	}
	ip := net.ParseIP(u.Hostname())
	if ip == nil || !(ip.IsPrivate() || ip.IsLoopback()) || !x509.NewCertPool().AppendCertsFromPEM([]byte(p.Certificate)) {
		return p, invalid
	}
	return p, nil
}

// Use only the explicitly imported public certificate for this LAN connection.
// Normal hostname and expiry checks still apply. No change to Windows trust.
func (c config) tlsConfig() *tls.Config {
	if c.Certificate == "" {
		return nil
	}
	roots := x509.NewCertPool()
	roots.AppendCertsFromPEM([]byte(c.Certificate))
	return &tls.Config{RootCAs: roots, MinVersion: tls.VersionTLS12}
}

func (c *config) prepare() {
	if c.Certificate != "" {
		local := *client
		local.Transport = &http.Transport{TLSClientConfig: c.tlsConfig(), MaxIdleConnsPerHost: 4}
		c.local = &local
	}
}

// Keep cloud and demo identities separate. A different server or certificate
// must never inherit the token from another pairing.
func identityFile(root, server, certificate string) string {
	hash := sha256.Sum256([]byte(server + "\x00" + certificate))
	return filepath.Join(root, fmt.Sprintf("pairing-%x.json", hash))
}
func remember(root string, c config) error {
	if c.Token == "" {
		return nil
	}
	return save(identityFile(root, c.Server, c.Certificate), c)
}
func recall(root, server, cert string) (config, bool) {
	var c config
	if !strings.HasPrefix(server, "https://") {
		return c, false
	}
	raw, err := os.ReadFile(identityFile(root, server, cert))
	if err != nil || json.Unmarshal(raw, &c) != nil || c.Token == "" || c.Server != server || c.Certificate != cert {
		return config{}, false
	}
	c.prepare()
	return c, true
}
