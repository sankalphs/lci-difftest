version.txt: VERSION
	@echo "generate version.txt"; sed "s/^/version /" VERSION > version.txt
