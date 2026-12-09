tc-names-star: names NTFS cannot hold (c/star*.txt, c/a<b.txt, c/p|q.txt) and c/con.txt. The blobs are added with
`git update-index --cacheinfo` (findings/xu_pub.py "extra" in xu.json), so the names never exist on the Windows disk.
Publish: `python findings/xu_pub.py publish tc-names-star`; run: `python findings/tc_tool.py win linux gh compare`.
