package starter

import "testing"

func TestIdentity(t *testing.T) {
	if Identity("starter") != "starter" {
		t.Fatal("identity changed input")
	}
}
