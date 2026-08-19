package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"time"
)

func main() {
	// Resolve .cache directory relative to backend_go/ (one level up from scripts/)
	cwd, err := os.Getwd()
	if err != nil {
		fmt.Fprintf(os.Stderr, "error resolving path: %v\n", err)
		os.Exit(1)
	}
	// When run from scripts/, go up one level; when run from backend_go/, stay
	base := cwd
	if filepath.Base(cwd) == "scripts" {
		base = filepath.Dir(cwd)
	}
	cacheDir := filepath.Join(base, ".cache")
	cacheFile := filepath.Join(cacheDir, "validation.json")

	if err := os.MkdirAll(cacheDir, 0755); err != nil {
		fmt.Fprintf(os.Stderr, "error creating cache dir: %v\n", err)
		os.Exit(1)
	}

	payload := map[string]any{
		"version":    1,
		"rebuilt_at": time.Now().UTC().Format(time.RFC3339Nano),
	}

	data, err := json.MarshalIndent(payload, "", "  ")
	if err != nil {
		fmt.Fprintf(os.Stderr, "error encoding JSON: %v\n", err)
		os.Exit(1)
	}

	if err := os.WriteFile(cacheFile, data, 0644); err != nil {
		fmt.Fprintf(os.Stderr, "error writing cache file: %v\n", err)
		os.Exit(1)
	}

	fmt.Printf("Rebuilt validation cache: %s\n", cacheFile)
}
