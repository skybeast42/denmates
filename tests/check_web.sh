#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Look at the folder of the download page, as web/make.sh made it or as it lies on the server: index.html, the
# three archives it links to (Windows, macOS, Linux), the source code of the parts of others in the image
# (den-box-<version>-sources.tar), THIRD_PARTY.md and SHA256SUMS.
#   bash tests/check_web.sh dist/webex
# What must hold:
#   The page runs nothing and fetches nothing: no script, no style sheet, picture, font or frame from anywhere.
#   Three addresses may stand in it and no other: Docker's page on who may use Docker Desktop free of charge,
#   and the company's legal notice and privacy page. Every other link points to a file lying beside the page,
#   which is there, or to a place in the page, which is there.
#   No gap of the template is left open (a gap is a name between two pairs of at signs).
#   The five languages stand in the order de, fr, it, en, es, each as <section id="de" ...>, with a row of links to
#   them on top. Each has the same parts in the same order: the same number of download links, of steps per
#   system and of paragraphs, and the same links.
#   The archives the page names are the three in the folder, of one version, the source code beside them is of
#   that version, and the page names the version in its text. THIRD_PARTY.md is there and linked.
#   SHA256SUMS lists these four files, and sha256sum -c passes.
#   The word "beast" is nowhere in the page, in any case, but in the company's name and in its addresses. No
#   dash longer than a hyphen.
# The page is read as text, with grep and sed. Nothing is fetched and no browser is asked.
# Required at the end: "check_web: 0 problems".
set -u
dir="${1:-}"
if [ -z "$dir" ] || [ ! -d "$dir" ]; then echo "usage: bash tests/check_web.sh dist/webex"; exit 2; fi
page="$dir/index.html"
# the addresses the page may name, and the company's name and mail address, which carry the one word
docker_page="https://docs.docker.com/subscription/desktop-license/"
legal_page="https://skybeast.ch/impressum"
privacy_page="https://skybeast.ch/datenschutz"
company="SkyBeast"
mail="info@skybeast.ch"
langs="de fr it en es"
p=0
ok()   { echo "ok: $*"; }
bad()  { echo "PROBLEM: $*"; p=$((p + 1)); }
show() { cut -c1-170 | sed 's/^/    /'; }
end()  { echo "check_web: $p problems"; if [ "$p" = 0 ]; then exit 0; fi; exit 1; }
if [ ! -f "$page" ]; then bad "there is no index.html in $dir"; end; fi

# the page as one line, so that a tag written over several lines is read like any other
flat="$(tr '\n\r\t' '   ' < "$page")"
# never <what it is, in words> <pattern>: the page must not hold it. Up to five places are shown, each with a
# little of what stands around it.
never() {
  local hits
  hits="$(printf '%s\n' "$flat" | grep -o -i -E ".{0,40}($2).{0,40}" | head -n 5)"
  if [ -z "$hits" ]; then return 0; fi
  bad "the page holds $1:"
  printf '%s\n' "$hits" | show
  return 1
}

# ---- nothing is run, nothing is fetched
clean=1
never "a script" '<script|[[:space:]]on[a-z]+[[:space:]]*=|javascript:' || clean=0
never "a tag that fetches a file" '<(link|img|image|picture|source|iframe|frame|object|embed|video|audio|track|use|base)([[:space:]/>]|$)' || clean=0
never "a src, a url( or another way to fetch a file" '[[:space:]](src|srcset|poster|data|background|action|formaction|ping|manifest|xlink:href)[[:space:]]*=|url[[:space:]]*\(|@import|@font-face|http-equiv' || clean=0
# an address anywhere in the page, in a link, a style or the text: only the three may be named
rest="${flat//"$docker_page"/}"; rest="${rest//"$legal_page"/}"; rest="${rest//"$privacy_page"/}"
hits="$(printf '%s\n' "$rest" | grep -o -i -E ".{0,40}(://|[\"'(=]//).{0,40}" | head -n 5)"
if [ -n "$hits" ]; then
  bad "the page names an address that is not one of the three it may name:"
  printf '%s\n' "$hits" | show
  clean=0
fi
if [ "$clean" = 1 ]; then ok "no script, no link, img or other tag that fetches a file, no src and no url(, and no address but the three the page may name"; fi

# ---- no gap left open
hits="$(grep -n -o -E '@@[A-Za-z0-9_]*(@@)?' "$page")"
if [ -n "$hits" ]; then bad "a gap of the template is not filled (line:gap):"; printf '%s\n' "$hits" | show
else ok "no gap of the template is left open"
fi

# ---- the links: each one belongs to an <a>, stands in double quotes, and leads somewhere that is there
all_href="$(printf '%s\n' "$flat" | grep -o -i -E 'href[[:space:]]*=' | wc -l)"
hrefs="$(printf '%s\n' "$flat" | grep -o -E '<a[[:space:]][^>]*href="[^"]*"' | sed -E 's/.*href="([^"]*)"$/\1/')"
read_href="$(printf '%s\n' "$hrefs" | grep -c .)"
ids="$(printf '%s\n' "$flat" | grep -o -E '[[:space:]]id="[^"]*"' | sed -E 's/.*id="([^"]*)"$/\1/')"
links_ok=1
if [ "$all_href" != "$read_href" ]; then
  bad "the page holds $all_href times href, and $read_href of them are links this check can read (an <a> with href=\"...\")"
  links_ok=0
fi
to_file=0; to_place=0; to_outside=0; told=""
# badlink <what is wrong with the link $h>: said once, however often the page holds that link
badlink() {
  links_ok=0
  case "$told" in *"|$h|"*) return 0 ;; esac
  told="$told|$h|"
  bad "$1"
}
while IFS= read -r h; do
  case "$h" in
    "$docker_page"|"$legal_page"|"$privacy_page") to_outside=$((to_outside + 1)) ;;
    "#"?*)
      if printf '%s\n' "$ids" | grep -q -x -F -e "${h#?}"; then to_place=$((to_place + 1))
      else badlink "the link $h points to no place in the page"
      fi ;;
    ""|"#"|.*|*/*|*:*|*\\*|*\?*|*"#"*|*%*|*"&"*)
      badlink "the link \"$h\" is not a file lying beside the page, and not one of the three addresses" ;;
    *)
      if [ -s "$dir/$h" ]; then to_file=$((to_file + 1))
      else badlink "the link $h has no file in the folder"
      fi ;;
  esac
done <<LIST
$hrefs
LIST
if [ "$links_ok" = 1 ]; then ok "$read_href links: $to_file to files that lie in the folder, $to_place to places in the page, $to_outside to the three addresses"; fi

# ---- the files: the archives of the page are those of the folder, three, of one version, and the source code
packed='\.(zip|tar\.gz|tar)$'
page_files="$(printf '%s\n' "$hrefs" | grep -E "$packed" | sort -u)"
dir_files="$(ls -A "$dir" | grep -E "$packed" | sort)"
files_ok=1
v=""
for sys in windows macos linux; do
  ext="tar.gz"; pat='tar\.gz'
  if [ "$sys" = windows ]; then ext="zip"; pat='zip'; fi
  f="$(printf '%s\n' "$page_files" | grep -E "^den-.+-$sys-amd64\.$pat\$")"
  if [ "$(printf '%s\n' "$f" | grep -c .)" != 1 ]; then
    bad "the page names not exactly one archive den-<version>-$sys-amd64.$ext"; files_ok=0; continue
  fi
  fv="${f#den-}"; fv="${fv%"-$sys-amd64.$ext"}"
  if [ -z "$v" ]; then v="$fv"
  elif [ "$fv" != "$v" ]; then bad "the archives of the page are not of one version: $v and $fv"; files_ok=0
  fi
done
if [ -n "$v" ] && ! printf '%s\n' "$page_files" | grep -q -x -F -e "den-box-$v-sources.tar"; then
  bad "the page does not link to the source code of the parts of others, den-box-$v-sources.tar"; files_ok=0
fi
if [ "$(printf '%s\n' "$page_files" | grep -c .)" != 4 ]; then
  bad "the page names $(printf '%s\n' "$page_files" | grep -c .) packed files, and it should be four: three archives and the source code"
  files_ok=0
fi
if [ "$page_files" != "$dir_files" ]; then
  bad "the packed files the page names are not those in the folder:"
  echo "    the page:   $(echo $page_files)"
  echo "    the folder: $(echo $dir_files)"
  files_ok=0
fi
if ! printf '%s\n' "$hrefs" | grep -q -x -F -e THIRD_PARTY.md || [ ! -s "$dir/THIRD_PARTY.md" ]; then
  bad "THIRD_PARTY.md should lie in the folder and be linked from the page"; files_ok=0
fi
if [ "$files_ok" = 1 ]; then ok "the three archives the page names are the three in the folder, of version $v, with the source code of that version and THIRD_PARTY.md"; fi
others="$(ls -A "$dir" | grep -v -x -F -e index.html -e SHA256SUMS -e THIRD_PARTY.md | grep -v -E "$packed")"
if [ -n "$others" ]; then echo "note: the folder also holds, unnamed by the page: $(echo $others)"; fi

# ---- the checksums
sums="$dir/SHA256SUMS"
if [ ! -f "$sums" ]; then bad "there is no SHA256SUMS in $dir"
else
  sums_ok=1
  if grep -q -v -E '^[0-9a-f]{64} [ *][^/]+$' "$sums"; then
    bad "SHA256SUMS holds a line that is not a checksum and a file's name"; sums_ok=0
  fi
  if [ "$(sed -E 's/^[0-9a-f]{64} [ *]//' "$sums" | sort)" != "$page_files" ]; then
    bad "SHA256SUMS does not list the packed files of the page, each once. It lists: $(sed -E 's/^[0-9a-f]{64} [ *]//' "$sums" | tr '\n' ' ')"
    sums_ok=0
  fi
  if ! said="$(cd "$dir" && sha256sum -c SHA256SUMS 2>&1)"; then
    bad "sha256sum -c SHA256SUMS does not pass:"; printf '%s\n' "$said" | show; sums_ok=0
  fi
  if [ "$sums_ok" = 1 ]; then ok "SHA256SUMS lists the $(grep -c . "$sums") packed files, and sha256sum -c passes for each"; fi
fi

# ---- the five languages: the same parts in the same order
# section <id>: what stands between <section id="<id>" ...> and its </section>
section() {
  local s="$flat"
  case "$s" in *"<section id=\"$1\""*) ;; *) return 0 ;; esac
  s="${s#*"<section id=\"$1\""}"; s="${s#*>}"
  printf '%s\n' "${s%%"</section>"*}"
}
# what a part is built of: its tags in their order, without those that only mark words inside a sentence
parts() {
  grep -o -E '<[a-zA-Z][a-zA-Z0-9]*' | tr 'A-Z' 'a-z' | grep -v -x -E '<(b|i|em|strong|span|code|kbd|abbr|small|br|wbr|sup|sub)' \
    | tr -d '<' | tr '\n' ' '
}
links() { grep -o -E 'href="[^"]*"' | sed -E 's/^href="([^"]*)"$/\1/' | tr '\n' ' '; }
# the number of steps in each numbered list, in their order: "3 2 2"
steps() {
  grep -o -i -E '</?(ol|li)([[:space:]>]|$)' | tr 'A-Z' 'a-z' | tr -d ' >' | awk '
    $0 == "<ol"  { n = 0; inside = 1; next }
    $0 == "</ol" { if (inside) out = out (out == "" ? "" : " ") n; inside = 0; next }
    $0 == "<li" && inside { n++ }
    END { print out }'
}
lang_ok=1
order="$(printf '%s\n' "$flat" | grep -o -E '<section id="[^"]*"' | sed -E 's/.*id="([^"]*)"$/\1/' | tr '\n' ' ')"
if [ "${order% }" != "$langs" ] || [ "$(printf '%s\n' "$flat" | grep -o -i -E '<section([[:space:]>]|$)' | wc -l)" != 5 ]; then
  bad "the page should hold five parts, <section id=\"..\"> for $langs in this order. It holds: ${order% }"; lang_ok=0
fi
before="${flat%%"<section"*}"
top="$(printf '%s\n' "$before" | links)"
if [ "${top% }" != "#de #fr #it #en #es" ]; then
  bad "the row of links on top should lead to #de #fr #it #en #es in this order. It leads to: ${top% }"; lang_ok=0
fi
first=""
for l in $langs; do
  s="$(section "$l")"
  if [ -z "$s" ]; then bad "the page has no part for the language $l"; lang_ok=0; continue; fi
  li="$(printf '%s\n' "$s" | links)"
  d="$(printf '%s\n' "$li" | tr ' ' '\n' | grep -c -E '\.(zip|tar\.gz)$')"
  st="$(printf '%s\n' "$s" | steps)"
  pa="$(printf '%s\n' "$s" | grep -o -i -E '<p([[:space:]>]|$)' | wc -l)"
  sk="$(printf '%s\n' "$s" | parts)"
  echo "    $l: $d download links, steps per system $st, $pa paragraphs, $(echo $sk | wc -w) parts, $(echo $li | wc -w) links"
  # the version stands in the text too, not only in the files' names
  if [ -n "$v" ]; then
    t="$s"
    for f in $page_files; do t="${t//"$f"/}"; done
    case "$t" in *"$v"*) ;; *) bad "the part $l does not name the version $v in its text"; lang_ok=0 ;; esac
  fi
  if [ -z "$first" ]; then
    first="$l"; d0="$d"; st0="$st"; pa0="$pa"; sk0="$sk"; li0="$li"
    if [ "$d" != 3 ] || [ "$(echo $st | wc -w)" != 3 ] || [ "$pa" = 0 ]; then
      bad "the part $l should hold three download links, steps for three systems and paragraphs"; lang_ok=0
    fi
    continue
  fi
  other=""
  if [ "$d" != "$d0" ]; then other="$other $d download links and not $d0;"; fi
  if [ "$st" != "$st0" ]; then other="$other steps per system $st and not $st0;"; fi
  if [ "$pa" != "$pa0" ]; then other="$other $pa paragraphs and not $pa0;"; fi
  if [ -z "$other" ] && [ "$sk" != "$sk0" ]; then other="$other the same numbers, but its parts are of another kind or in another order;"; fi
  if [ "$li" != "$li0" ]; then other="$other its links are not the same, or not in the same order;"; fi
  if [ -n "$other" ]; then bad "the part $l is not built like the part $first:${other%;}"; lang_ok=0; fi
done
if [ "$lang_ok" = 1 ]; then ok "$langs: the same parts in the same order, and each names the version $v"; fi

# ---- two things the texts never hold
# the one word: the company's name and its addresses carry it and are taken out first, line by line
hits="$(sed -e "s|$legal_page||g" -e "s|$privacy_page||g" -e "s|$mail||g" -e "s|$company||g" "$page" | grep -n -i 'beast')"
if [ -n "$hits" ]; then bad "the page holds the word \"beast\" outside the company's name and addresses (line:text):"; printf '%s\n' "$hits" | show
else ok "the word \"beast\" is nowhere in the page but in the company's name $company and its addresses"
fi
# the dashes longer than a hyphen, U+2012 to U+2015, as letters and as the page could spell them out
hits="$(LC_ALL=C grep -n -e $'\xe2\x80\x92' -e $'\xe2\x80\x93' -e $'\xe2\x80\x94' -e $'\xe2\x80\x95' "$page"
        grep -n -i -E '&(mdash|ndash|horbar|#0*821[0-3]|#x0*201[2-5]);' "$page")"
if [ -n "$hits" ]; then bad "the page holds a long dash (line:text):"; printf '%s\n' "$hits" | show
else ok "no long dash in the page"
fi

end
