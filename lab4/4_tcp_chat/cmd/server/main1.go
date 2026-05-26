package main

import (
	"fmt"
	"strings"
	"sync"
	"tcp_chat/internal"

	"fyne.io/fyne/v2"
	"fyne.io/fyne/v2/app"
	"fyne.io/fyne/v2/container"
	"fyne.io/fyne/v2/widget"
)

func main() {
	a := app.New()
	w := a.NewWindow("Chat Server")
	w.Resize(fyne.NewSize(700, 500))

	portEntry := widget.NewEntry()
	portEntry.SetText("8888")
	portEntry.SetPlaceHolder("port")

	status := widget.NewLabel("Stopped")
	clientsLabel := widget.NewLabel("Clients: 0")

	history := widget.NewMultiLineEntry()
	history.Wrapping = fyne.TextWrapWord
	history.Disable()

	var (
		srv     *internal.Server
		mu      sync.Mutex
		lines   []string
		linesMu sync.Mutex
	)

	appendHistory := func(text string) {
		linesMu.Lock()
		lines = append(lines, text)
		if len(lines) > 500 {
			lines = lines[len(lines)-500:]
		}
		s := strings.Join(lines, "\n")
		linesMu.Unlock()
		fyne.Do(func() {
			history.SetText(s)
		})
	}

	var clientCount int

	startBtn := widget.NewButton("Start", func() {
		mu.Lock()
		defer mu.Unlock()
		if srv != nil {
			return
		}
		var port int
		fmt.Sscanf(portEntry.Text, "%d", &port)
		if port <= 0 || port > 65535 {
			status.SetText("Invalid port")
			return
		}

		srv = internal.NewServer()
		srv.OnMessage = func(text string) {
			appendHistory(text)
		}
		srv.OnClient = func(nick string, connected bool) {
			if connected {
				clientCount++
			} else {
				clientCount--
				if clientCount < 0 {
					clientCount = 0
				}
			}
			fyne.Do(func() {
				clientsLabel.SetText(fmt.Sprintf("Clients: %d", clientCount))
			})
			appendHistory(fmt.Sprintf("[%s %s]", nick, map[bool]string{true: "joined", false: "left"}[connected]))
		}

		if err := srv.Start(port); err != nil {
			status.SetText("Error: " + err.Error())
			srv = nil
			return
		}
		status.SetText(fmt.Sprintf("Listening on :%d", port))
		portEntry.Disable()
	})

	stopBtn := widget.NewButton("Stop", func() {
		mu.Lock()
		defer mu.Unlock()
		if srv == nil {
			return
		}
		srv.Stop()
		srv = nil
		clientCount = 0
		status.SetText("Stopped")
		clientsLabel.SetText("Clients: 0")
		portEntry.Enable()
	})

	btns := container.NewGridWithColumns(2, startBtn, stopBtn)

	top := container.NewGridWithColumns(4,
		widget.NewLabel("Port:"), portEntry,
		clientsLabel, btns,
	)

	w.SetContent(container.NewBorder(top, status, nil, nil, history))
	w.ShowAndRun()
}
