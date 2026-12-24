# A small project, and stand-ins that only write down what was opened.
mkdir -p bin viewer
echo "Flat white" > app.py; echo "# Notes" > notes.md; printf 'PK\0\1' > menu.docx
cat > bin/herdr <<'H'
#!/bin/bash
case "$1 $2" in
  "pane get") echo '{"result":{"pane":{"tab_id":"w1:t1"}}}';;
  "pane list") echo '{"result":{"panes":[{"pane_id":"w1:p2","tab_id":"w1:t1","focused":true}]}}';;
  "pane process-info") echo "{\"result\":{\"process_info\":{\"foreground_processes\":[{\"argv\":[\"$([ -e opened.log ] && echo view-default-w1-t1)\"]}]}}}";;
  "pane split") echo '{"result":{"pane":{"pane_id":"w1:p2"}}}';;
  "pane run") echo "inline: $(cat "${4#exec sh }")" >> opened.log;;
esac
H
printf '#!/bin/bash\necho "external: $*" >> opened.log\n' > bin/open
printf '#!/bin/bash\necho "inline: $*" >> opened.log\n' > bin/fresh
printf '#!/bin/bash\necho "{\\"browsers\\":[]}"\n' > bin/terminal-browser
chmod +x bin/*
echo 'export PATH="$PWD/bin:$PATH" HERDR_PANE_ID=w1:p1 HERDR_SESSION= HERDR_VIEWER_HOME="$PWD/viewer"' > env
