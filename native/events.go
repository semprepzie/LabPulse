package main

import (
	"context"
	"github.com/gorilla/websocket"
	"net/http"
	"strings"
	"time"
)

func pulse(wake chan struct{}) {
	select {
	case wake <- struct{}{}:
	default:
	}
}

// The server can request a fresh heartbeat. Jobs still pass through the authenticated API.
func notifications(ctx context.Context, c config, wake chan struct{}) {
	dialer := *websocket.DefaultDialer
	if c.Certificate != "" {
		dialer.TLSClientConfig = c.tlsConfig()
		dialer.Proxy = nil
	}
	for ctx.Err() == nil {
		conn, _, err := dialer.DialContext(ctx, "wss"+strings.TrimPrefix(c.Server, "https")+"/device-live", http.Header{"Authorization": {"Bearer " + c.Token}})
		if err == nil {
			stop := context.AfterFunc(ctx, func() { conn.Close() })
			conn.SetReadLimit(64)
			for {
				conn.SetReadDeadline(time.Now().Add(30 * time.Second))
				_, msg, e := conn.ReadMessage()
				if e != nil {
					break
				}
				if string(msg) == "wake" {
					pulse(wake)
				}
			}
			stop()
			conn.Close()
		}
		select {
		case <-ctx.Done():
			return
		case <-time.After(4 * time.Second):
		}
	}
}
