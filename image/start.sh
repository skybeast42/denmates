#!/bin/bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# The first program of the box, as root. It lies in the image outside of what an update exchanges (/den/start.sh), so it is
# there whatever an update brings (ticket 40). /den/app is a link: to /den/box, the version of the image, or to a newer
# one that server/renew.py laid beside it. After such a change /den/trying names what ran before and what is tried. The
# new one gets one start and three minutes to show the page. When it does not, the box starts again with the one before.
# Small on purpose: what is wrong here only a new image can mend.
own="$PATH"   # the one of the image, for the part that is not root (image/entrypoint.sh)
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
trying=/den/trying
if [ -f "$trying" ]; then
  { read -r old; read -r new; read -r was; } < "$trying"
  if [ -n "$was" ] && [ -f "$old/image/entrypoint.sh" ]; then
    ln -sfn "$old" /den/app.back && mv -Tf /den/app.back /den/app
    echo "${new##*/new-}" > /den/failed; chmod 644 /den/failed
    rm -rf "$trying" "$new"
    echo "den: version ${new##*/new-} did not come up. The version before runs again."
  elif [ -z "$was" ]; then
    echo started >> "$trying"
    (
      good=0
      for _ in $(seq 60); do
        sleep 3
        case "$(curl -s -m 5 -o /dev/null -w '%{http_code}' "http://127.0.0.1:${DEN_PORT:-7300}/")" in
          200|401) good=$((good + 1)) ;;   # 401: the page has a password
          *) good=0 ;;
        esac
        if [ "$good" -ge 3 ]; then
          rm -f "$trying" /den/failed
          for d in /den/new-*; do if [ -d "$d" ] && [ "$d" != "$new" ]; then rm -rf "$d"; fi; done
          echo "den: version ${new##*/new-} is up."
          exit 0
        fi
      done
      kill -TERM 1   # Docker starts the box again, and then the part above goes back
    ) &
  fi
fi
PATH="$own" exec /den/app/image/entrypoint.sh "$@"
