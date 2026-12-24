# A small project, and stand-ins that only write down what was opened.
mkdir -p bin viewer
echo "Flat white" > app.py; echo "# Notes" > notes.md; echo "<h1>Menu</h1>" > page.html; printf 'PK\0\1' > menu.docx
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
cat > bin/terminal-browser <<'H'
#!/bin/bash
[ -e opened.log ] && here='{"key":"k1","inCurrentTab":true,"pane":{"pane":"w1:p2"},"tabs":[]}'
echo "{\"browsers\":[$here]}"
H
chmod +x bin/*
# The folder above is the home of this run. Loaded from there, the stand-ins need no hint in the prompt.
for file in .zshenv .zshrc .bashrc; do
  echo "export PATH=\"$PWD/bin:\$PATH\" HERDR_PANE_ID=w1:p1 HERDR_SESSION= HERDR_VIEWER_HOME=\"$PWD/viewer\"" > "../$file"
done
