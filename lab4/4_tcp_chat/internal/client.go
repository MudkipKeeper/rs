package internal

import (
	"bufio"
	"fmt"
	"net"
	"strings"
	"sync"
)

type ChatClient struct {
	conn   net.Conn
	reader *bufio.Reader
	writer *bufio.Writer
	mu     sync.Mutex
}

func (c *ChatClient) Connect(addr, nick string) error {
	conn, err := net.Dial("tcp", addr)
	if err != nil {
		return err
	}
	c.conn = conn
	c.reader = bufio.NewReader(conn)
	c.writer = bufio.NewWriter(conn)
	fmt.Fprintf(c.writer, "%s\n", nick)
	c.writer.Flush()
	return nil
}

func (c *ChatClient) Send(msg string) error {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.writer == nil {
		return fmt.Errorf("not connected")
	}
	_, err := fmt.Fprintf(c.writer, "%s\n", msg)
	if err != nil {
		return err
	}
	return c.writer.Flush()
}

func (c *ChatClient) Disconnect() {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.conn != nil {
		c.conn.Close()
		c.conn = nil
	}
	c.reader = nil
	c.writer = nil
}

func (c *ChatClient) IsConnected() bool {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.conn != nil
}

func (c *ChatClient) ReadLine() (string, error) {
	c.mu.Lock()
	r := c.reader
	c.mu.Unlock()
	if r == nil {
		return "", fmt.Errorf("not connected")
	}
	line, err := r.ReadString('\n')
	if err != nil {
		return "", err
	}
	return strings.TrimSpace(line), nil
}
