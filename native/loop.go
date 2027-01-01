package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

type completion struct {
	r    result
	caps inventory
}

var jobID = regexp.MustCompile("^[a-f0-9]{24}$")

type signals struct {
	wake   chan struct{}
	update func(string, string, string, reply)
}

func loop(ctx context.Context, root string, c config, delay time.Duration, sample func() row, scan func() inventory, work func(string, job) result, hooks ...signals) error {
	var ui signals
	if len(hooks) > 0 {
		ui = hooks[0]
	}
	detail := "Ready for lab checks"
	caps := inventory{"Client": "Windows", "Folders": "1", "OS": "Windows", "arch": "x64"}
	scanned := int64(0)
	busy := ""
	last := ""
	notice := ""
	done := make(chan completion, 1)
	jobs := filepath.Join(root, "windows-jobs")
	if e := os.MkdirAll(jobs, 0700); e != nil {
		return e
	}
	for {
		select {
		case completed := <-done:
			busy = ""
			if completed.caps != nil {
				caps = completed.caps
				scanned = time.Now().Unix()
			}
			if completed.r.ID != "" {
				if e := save(filepath.Join(jobs, completed.r.ID), completed.r); e != nil {
					return e
				}
				detail = completed.r.Detail
				fmt.Println(completed.r.Detail)
			}
		default:
		}
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if busy == "" && time.Now().Unix()-scanned > 300 {
			busy = "Inventory"
			go func() { done <- completion{caps: scan()}; pulse(ui.wake) }()
		}
		c.Seq = max(c.Seq+1, time.Now().UnixNano())
		var response reply
		body := sample()
		body["seq"], body["caps"], body["scanned"], body["busy"], body["allows_install"] = c.Seq, caps, scanned, busy, false
		e := c.post("heartbeat", body, &response)
		status := "Connected as " + c.ID + " | monitoring active"
		if e != nil {
			status = e.Error()
		}
		if last != status {
			fmt.Println(status)
			last = status
		}
		if response.Notice != notice {
			notice = response.Notice
			fmt.Printf("Announcement: %q\n", notice)
		}
		if ui.update != nil {
			activity := detail
			if busy != "" {
				activity = "In progress: " + busy
			}
			ui.update(status, activity, notice, response)
		}
		if t := response.Task; ctx.Err() == nil && e == nil && t != nil && busy == "" && jobID.MatchString(t.ID) {
			ledger := filepath.Join(jobs, t.ID)
			if data, err := os.ReadFile(ledger); err == nil {
				var stored result
				if json.Unmarshal(data, &stored) != nil {
					return errors.New("Invalid local task record")
				}
				if t.Kind == "check" && len(stored.Stages) == 0 {
					// Fixed, read-only checks can safely be repeated after interruption.
					if err = os.Remove(ledger); err != nil {
						return err
					}
					continue
				}
				var ack row
				if err = c.post("result", stored, &ack); err != nil {
					fmt.Println(err)
				} else {
					pulse(ui.wake)
				}
			} else if os.IsNotExist(err) {
				if err = save(ledger, result{ID: t.ID, Detail: "Interrupted, review before retry"}); err != nil {
					return err
				}
				busy = t.Kind
				fmt.Printf("Faculty task: %q\n", busy)
				go func(task job) {
					r := work(root, task)
					var refreshed inventory
					if task.Kind == "scan" || (r.OK && strings.HasPrefix(task.Kind, "app_")) {
						refreshed = scan()
					}
					done <- completion{r, refreshed}
					pulse(ui.wake)
				}(*t)
			} else {
				return err
			}
		}
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-ui.wake:
		case <-time.After(delay):
		}
	}
}
