#!/bin/sh
git log --reverse --format='- %s (%ad)' --date=format:%Y-%m-%d "$1..HEAD"
