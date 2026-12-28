#!/usr/bin/env python3
"""Create a temporary .circ with only the program ROM contents replaced."""
from pathlib import Path
import re
import sys
source, hex_file, output = map(Path, sys.argv[1:])
words=hex_file.read_text().split()
if len(words)>1024 or any(not re.fullmatch('[0-9a-fA-F]{8}',w) for w in words):
    raise ValueError("ROM image must contain at most 1024 32-bit words")
contents='addr/data: 10 32\n'+'\n'.join(' '.join(words[i:i+8]) for i in range(0,len(words),8))+'\n'
new,n=re.subn(r'(<a name="contents">)addr/data: 10 32\n.*?(</a>)',
              lambda m:m[1]+contents+m[2],source.read_text(),count=1,flags=re.S)
if n!=1: raise ValueError("Could not locate instruction ROM")
output.write_text(new)
