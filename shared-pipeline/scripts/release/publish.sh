#!/usr/bin/env bash
# 按顺序发布还没发过的卡。每份都先建草稿、传齐附件，再公开，中途失败不会留下残缺的 Release；重新运行会跳过已发布的。
# 只由 release.yml 调用。用法：publish.sh 提交号 pending.json 说明目录 附件目录
#   pending.json  check.py 算出的待发列表；说明在 <说明目录>/<卡目录>.md，附件在 <附件目录>/<卡目录>/
set -euo pipefail
sha="$1" pending="$2" notes="$3" dist="$4"

# tag 在公开的那一刻由 GitHub 打在 main 最新的提交上，所以要确认它还是检查过的这个提交；不是就停下，由后面那次运行发布
still_main() {
  local head
  head="$(gh api "repos/$GH_REPO/commits/main" --jq .sha)"
  [ "$head" = "$sha" ] && return
  echo "::notice::main 已有更新的提交 ${head:0:7}，剩下的从 $1 起由后面那次运行发布"
  exit 0
}

publish_one() {
  local slug="$1" tag="$2" name="$3" latest="$4" tagged files
  files=("$dist/$slug"/*)
  [ "${#files[@]}" -eq 4 ] || { echo "::error::$slug 应有 4 个附件，现在有 ${#files[@]} 个"; return 1; }

  still_main "$tag"

  # 上次运行中断留下的草稿：只清理本工作流自己建的
  gh api --paginate "repos/$GH_REPO/releases?per_page=100" \
    --jq ".[] | select(.draft and .tag_name == \"$tag\") | \"\(.id) \(.author.login)\"" > "$RUNNER_TEMP/drafts"
  while read -r id author; do
    [ "$author" = "github-actions[bot]" ] || { echo "::error::已有 $author 建的 $tag 草稿，请先处理它"; return 1; }
    gh api -X DELETE "repos/$GH_REPO/releases/$id"
  done < "$RUNNER_TEMP/drafts"

  gh release create "$tag" --draft --title "$name" --notes-file "$notes/$slug.md" "${files[@]}"
  still_main "$tag"  # 传附件要一会儿，公开前再看一次；留下的草稿由后面那次运行清掉
  gh release edit "$tag" --draft=false --latest="$latest"

  tagged="$(gh api "repos/$GH_REPO/git/ref/tags/$tag" --jq .object.sha)"
  [ "$tagged" = "$sha" ] || { echo "::error::$tag 打在了 ${tagged:0:7}，应为 ${sha:0:7}"; return 1; }
  echo "::notice::已发布 $tag"
}

shopt -s nullglob
while IFS=$'\t' read -r slug tag name latest; do
  publish_one "$slug" "$tag" "$name" "$latest" < /dev/null
done < <(jq -r '.[] | [.slug, .tag, .name, (.latest | tostring)] | @tsv' "$pending")
