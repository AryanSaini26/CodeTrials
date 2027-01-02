package probe

import (
	"os"
	"testing"
)

func TestControl(t *testing.T) {}

func TestA(t *testing.T) {
	if os.Getenv("CANDIDATE") == "yes" {
		t.Skip("disabled")
	}
	t.Fatal("baseline failure")
}

func TestB(t *testing.T) {
	if os.Getenv("CANDIDATE") != "yes" {
		t.Skip("original skip")
	}
}
