#!/bin/bash
# Planted-failure demo for the README first screen: runs on a scratch copy or a temp file,
# never edits the tree. Expected exit code: 1.
./agents-lint --rules AGENTS.md --diff fixtures/bad-05-hardcoded-password/change.diff --message fixtures/bad-05-hardcoded-password/message.txt
