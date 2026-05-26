package internal

import (
	"bufio"
	"fmt"
	"net"
	"strings"
	"sync"
)

type ClientConn struct {
	Conn     net.Conn
	Nickname string
}

type Server struct {
	listener net.Listener
	clients  map[net.Conn]*ClientConn
	mu       sync.RWMutex
	running  bool
	muRun    sync.Mutex

	OnMessage func(text string)
	OnClient  func(nick string, connected bool)
}

func NewServer() *Server {
	return &Server{
		clients: make(map[net.Conn]*ClientConn),
	}
}

func (s *Server) Start(port int) error {
	s.muRun.Lock()
	defer s.muRun.Unlock()
	if s.running {
		return fmt.Errorf("already running")
	}

	ln, err := net.Listen("tcp", fmt.Sprintf(":%d", port))
	if err != nil {
		return err
	}
	s.listener = ln
	s.running = true

	go s.acceptLoop()
	return nil
}

func (s *Server) Stop() {
	s.muRun.Lock()
	defer s.muRun.Unlock()
	if !s.running {
		return
	}
	s.running = false
	if s.listener != nil {
		s.listener.Close()
	}

	s.mu.Lock()
	for _, c := range s.clients {
		c.Conn.Close()
	}
	s.clients = make(map[net.Conn]*ClientConn)
	s.mu.Unlock()
}

func (s *Server) IsRunning() bool {
	s.muRun.Lock()
	defer s.muRun.Unlock()
	return s.running
}

func (s *Server) acceptLoop() {
	for {
		conn, err := s.listener.Accept()
		if err != nil {
			s.muRun.Lock()
			running := s.running
			s.muRun.Unlock()
			if !running {
				return
			}
			if s.OnMessage != nil {
				s.OnMessage("accept error: " + err.Error())
			}
			continue
		}
		go s.handleClient(conn)
	}
}

func (s *Server) handleClient(conn net.Conn) {
	defer conn.Close()

	reader := bufio.NewReader(conn)
	conn.Write([]byte("Enter your nickname: "))
	nick, err := reader.ReadString('\n')
	if err != nil {
		return
	}
	nick = strings.TrimSpace(nick)
	if nick == "" {
		conn.Write([]byte("nickname cannot be empty\n"))
		return
	}

	client := &ClientConn{Conn: conn, Nickname: nick}
	s.mu.Lock()
	s.clients[conn] = client
	s.mu.Unlock()

	if s.OnClient != nil {
		s.OnClient(nick, true)
	}
	if s.OnMessage != nil {
		s.OnMessage(fmt.Sprintf("%s connected from %s", nick, conn.RemoteAddr()))
	}

	for {
		msg, err := reader.ReadString('\n')
		if err != nil {
			break
		}
		msg = strings.TrimSpace(msg)
		if msg == "" {
			continue
		}
		if msg == "/exit" {
			break
		}
		if s.OnMessage != nil {
			s.OnMessage(fmt.Sprintf("%s: %s", nick, msg))
		}
	}

	s.mu.Lock()
	delete(s.clients, conn)
	s.mu.Unlock()

	if s.OnClient != nil {
		s.OnClient(nick, false)
	}
	if s.OnMessage != nil {
		s.OnMessage(fmt.Sprintf("%s disconnected", nick))
	}
}
