cd out && git init -q && git checkout -q -b "$1"
git config user.name "github-actions[bot]"; git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add . && git commit -q -m "$2" && git push -q -f "https://x-access-token:${TOKEN}@github.com/${REPO}.git" "$1"
