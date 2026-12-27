---
name: skill-repo-sync
description: "Publish/sync self-written Hermes skills to a GitHub repo."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [skills, github, sync, cron, ssh-deploy-key]
    related_skills: [hermes-agent-skill-authoring, hermes-agent]
---

# 个人 skill 仓库同步（KingJin-web/skill）

把「我自己写的」Hermes skill 打包成一个带文档的 GitHub 仓库并自动同步：每个 skill 一个文件夹（`SKILL.md` 原样 + 自动生成的 `README.md` + 原有的 references、scripts、templates 子目录），根目录一份索引 README，cron 每天自动 commit/push。

## When to Use

- 用户说「把我的 skill 传到这个仓库 / 做好说明文档 / 后面自动更新」
- 新写了一个自写 skill，要让它出现在仓库里
- 仓库同步失败，或要验证同步是否成功
- 用户问「仓库里有没有 X / 传了哪些」

## 现有配置（先核对，别重建）

| 项 | 值 |
|---|---|
| 仓库 | `github.com/KingJin-web/skill`（public，默认分支 main） |
| 本地 clone | `/root/skill-repo` |
| 同步脚本 | `/root/.hermes/scripts/skill_repo_sync.py`（`SKILLS` 白名单 + README 生成 + git push） |
| 自动同步 | cron `8948079d020e`，每天 04:30，no_agent，deliver=local |
| 部署 key | `/root/.ssh/skill_repo`（600，带口令）；口令在 `/root/.ssh/skill_askpass.sh`（700） |
| agent socket | `/root/.ssh/skill_agent.sock`（固定路径，脚本里复用） |

**只收「我编写的」skill** —— 脚本里的 `SKILLS` 白名单（当前 11 条；合并/删除自写 skill 后要同步改这里）。不要按 `author: Hermes Agent` 全量扫描：那会把 bundled 和移植过来的也算进去，用户明确只要自己写的。

**上传前脱敏**：仓库是 public，脚本里 `SCRUB` 列表会在复制后替换真实域名 / 服务器 IP / 主机名（`example.com`→`example.com`、`<server-ip>`→`<server-ip>`、`<server-name>`→`<server-name>`，并把 `server-baseline.md` 改名 `server-baseline.md`）。发现新的敏感串就往 `SCRUB` 里加一条；源文件（`~/.hermes/skills/`）保持原样不动。

## 步骤

1. **新建/更新一个自写 skill 后**，在 `skill_repo_sync.py` 的 `SKILLS` 里加一条 dict：`src`（相对 `~/.hermes/skills` 的路径）、分类字段（可为空）、`title`、`summary`、`when`、`points`（3–5 条要点）——字段名照抄同文件里已有的条目。不加就不会同步。
2. `python3 skill_repo_sync.py --dry-run` 看数量对不对 → 再跑真实同步（生成 README、commit、push）。
3. 验证：`git -C /root/skill-repo log --oneline | head -3`；`curl -s -o /dev/null -w '%{http_code}' https://raw.githubusercontent.com/KingJin-web/skill/main/README.md` → 200。
4. 幂等验证：再跑一次应输出 `no changes`。
5. **合并/删除自写 skill 后**：从 `SKILLS` 删掉对应 dict → `--dry-run` 看条数 → 真跑（脚本用 `git add -A`，仓库里旧目录会被删掉）→ 再跑一次确认 `no changes`。只删本地目录不改白名单时脚本只打印 `skip (missing)`，仓库里的旧副本会永远留着。

## 仓库内目录形状

```
README.md                       # 索引表：分类 / skill / 一句话说明
<cat>/<skill>/SKILL.md          # 原样复制
<cat>/<skill>/README.md         # 自动生成：简介 / 何时用 / 核心要点 / 文件表 / 安装命令
<cat>/<skill>/ 下的 references、scripts、templates 子目录   # 原样复制
```

顶层 skill（无分类）直接放根目录。

## 坑

- **生成的文件里不能有时间戳**（包括 README 里的「最近同步」行）——每次运行都会变，于是每天都多一个空 commit。时间只写在 commit message 里；改完用「第二次跑 = `no changes`」确认。
- 私钥带口令时，自动化走 ssh-agent + askpass：`SSH_AUTH_SOCK=<固定 socket>` → `ssh-agent -a $SSH_AUTH_SOCK` → `SSH_ASKPASS=<helper> SSH_ASKPASS_REQUIRE=force ssh-add <key>`；脚本里先 `ssh-add -l` 判断是否已加载。
- **死掉的 ssh-agent 会留下 socket 文件**：此时 `ssh-add -l` 返回 2（Connection refused），若脚本只判断 `if not os.path.exists(SOCK)` 就会跳过重启 agent，接着 `ssh-add` 直接 exit 2（报错指向 ssh-add，很容易误判成 key 问题）。正确做法：`ssh-add -l` 失败时先 `os.unlink(SOCK)` 再 `ssh-agent -a`。已修进 `~/.hermes/scripts/skill_repo_sync.py` 的 `ensure_ssh()`。
- 用 `ssh-keygen -y -f <key> -P '<pass>'` 先验证私钥+口令（输出公钥，只看前缀），别等 push 时才炸。
- 写私钥到 `~/.ssh/` 的 heredoc 重定向会被审批系统判成「overwrite system file」并要求批准；被 BLOCK 就停下告诉用户，不要换写法重试。用户说「不需要审批」后再执行同一命令即可（会命中已保存的 always 允许）。
- 仓库是 public，skill 里含服务器 IP / 主机名 / 邮箱。上传完主动提醒：可改 private，或先脱敏再传。
- 绝不在回复或日志里回显私钥、口令。

## 重建（仓库/配置丢了时）

```bash
# 1) 私钥：写到 ~/.ssh/skill_repo (600) 后用 ssh-keygen -y 验口令
# 2) agent + key
export SSH_AUTH_SOCK=/root/.ssh/skill_agent.sock
ssh-agent -a "$SSH_AUTH_SOCK" >/dev/null
SSH_ASKPASS=/root/.ssh/skill_askpass.sh SSH_ASKPASS_REQUIRE=force ssh-add /root/.ssh/skill_repo
git clone git@github.com:KingJin-web/skill.git /root/skill-repo
# 3) 同步 + 定时
python3 /root/.hermes/scripts/skill_repo_sync.py
hermes cron create "30 4 * * *" --name "skill-repo-sync" --script skill_repo_sync.py --no-agent --deliver local
```
