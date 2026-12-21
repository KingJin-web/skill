# Spring Boot jar 部署（systemd + H2）

> 把 Spring Boot jar 装成 systemd 服务的标准步骤与卸载流程。

**仓库路径**：`devops/spring-boot-deploy-systemd`

## 何时用

部署 / 上线 Spring Boot、Java 服务。

## 核心要点

- H2 profile 的配置要点
- systemd unit 模板
- 验证：端口、日志、HTTP 探活
- Teardown：stop / disable / 删文件 / 删用户 / 关防火墙

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | agent 读取的 skill 原文（frontmatter + 指令） |

## 安装

```bash
cp -r devops/spring-boot-deploy-systemd ~/.hermes/skills/devops/
```
