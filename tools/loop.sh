#!/bin/bash
# Read the resorts once an hour, 06:00-17:59 Japan time, for up to 5 hours. Exit 3 = still daytime, start a successor.
push(){ ( cd out && rm -rf .git && git init -q -b status && git add . && git -c user.name=github-actions -c user.email=41898282+github-actions[bot]@users.noreply.github.com commit -qm status &&
  git -c http.extraheader="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$TOKEN" | base64 -w0)" push -qf "https://github.com/$GITHUB_REPOSITORY" status ); }
day(){ local h; h=$(TZ=Asia/Tokyo date +%-H); [ "$h" -ge 6 ] && [ "$h" -le 17 ]; }
# GitHub often skips the 05:00-06:00 start times. A run that starts between 01:00 and 05:59 waits for 06:00, then hands over.
if [ "$GITHUB_EVENT_NAME" = schedule ]; then
  now=$(date +%s); six=$(TZ=Asia/Tokyo date -d 06:00 +%s); left=$((six-now))
  [ $left -gt 0 ] && [ $left -le 18000 ] && { sleep $((left+5)); exit 3; }
fi
end=$((SECONDS+18000)); first=1
while [ -n "$first" ] || day; do
  t=$SECONDS
  cp data/status.json old.json
  if git fetch -q --depth=1 origin status; then
    git show FETCH_HEAD:status.json > old.json
    git show FETCH_HEAD:geto-images.json > imgs.json || rm -f imgs.json
  fi
  [ "$GITHUB_EVENT_NAME" = push ] && [ -n "$first" ] && rm -f imgs.json
  python3 tools/status.py old.json imgs.json && push
  python3 tools/sz.py out/status.json 900 && push
  first=
  [ $((t+3600)) -gt $end ] && break
  day || break
  left=$((t+3600-SECONDS)); [ $left -gt 0 ] && sleep $left
done
day && exit 3
exit 0
