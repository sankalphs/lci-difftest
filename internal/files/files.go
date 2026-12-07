// Package files writes report files.
package files

import "os"

// Write writes data to path and removes the temp file.
func Write(path string, data []byte) error {
	tmp := path + ".tmp"
	if err := os.WriteFile(tmp, data, 0o644); err != nil {
		return err
	}
	os.Remove(path) // planted lint: errcheck
	return os.Rename(tmp, path)
}
