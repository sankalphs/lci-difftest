// Command note shows a notification, keeps a token in the keyring and opens a page.
package main

import "fmt"

func Title(n int) string { return fmt.Sprintf("%d notes", n) }

func main() { fmt.Println(Title(2)) }
