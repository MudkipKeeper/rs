package main

import (
	"tcp_chat/internal"

	"fyne.io/fyne/v2"
	"fyne.io/fyne/v2/app"
	"fyne.io/fyne/v2/container"
	"fyne.io/fyne/v2/widget"
)

func main() {
	a := app.New()
	w := a.NewWindow("Chat Client")
	w.Resize(fyne.NewSize(500, 250))

	addrEntry := widget.NewEntry()
	addrEntry.SetText("localhost:8888")
	addrEntry.SetPlaceHolder("server:port")

	nickEntry := widget.NewEntry()
	nickEntry.SetPlaceHolder("nickname")

	msgEntry := widget.NewEntry()
	msgEntry.SetPlaceHolder("message")

	status := widget.NewLabel("Disconnected")

	var client internal.ChatClient

	connectBtn := widget.NewButton("Connect", func() {
		if client.IsConnected() {
			return
		}
		err := client.Connect(addrEntry.Text, nickEntry.Text)
		if err != nil {
			status.SetText("Error: " + err.Error())
			return
		}
		status.SetText("Connected")
		addrEntry.Disable()
		nickEntry.Disable()

		go func() {
			for {
				line, err := client.ReadLine()
				if err != nil {
					fyne.Do(func() {
						status.SetText("Disconnected")
						addrEntry.Enable()
						nickEntry.Enable()
					})
					client.Disconnect()
					return
				}
				fyne.Do(func() {
					status.SetText("Server: " + line)
				})
			}
		}()
	})

	disconnectBtn := widget.NewButton("Disconnect", func() {
		if !client.IsConnected() {
			return
		}
		_ = client.Send("/exit")
		client.Disconnect()
		status.SetText("Disconnected")
		addrEntry.Enable()
		nickEntry.Enable()
	})

	sendBtn := widget.NewButton("Send", func() {
		if !client.IsConnected() {
			status.SetText("Not connected")
			return
		}
		if msgEntry.Text == "" {
			return
		}
		err := client.Send(msgEntry.Text)
		if err != nil {
			status.SetText("Send error: " + err.Error())
			return
		}
		msgEntry.SetText("")
	})

	top := container.NewGridWithColumns(4,
		widget.NewLabel("Server:"), addrEntry,
		widget.NewLabel("Nick:"), nickEntry,
	)

	mid := container.NewGridWithColumns(3,
		connectBtn, disconnectBtn, widget.NewLabel(""),
	)

	bottom := container.NewBorder(nil, nil,
		widget.NewLabel("Msg:"), sendBtn,
		msgEntry,
	)

	w.SetContent(container.NewBorder(
		container.NewVBox(top, mid),
		container.NewVBox(bottom, status),
		nil, nil,
		widget.NewLabel(""),
	))

	w.ShowAndRun()
}
