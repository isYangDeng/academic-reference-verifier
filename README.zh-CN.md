![Academic Reference Verifier 参考文献核查示例](docs/cover.svg)

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> &nbsp; / &nbsp; <a href="#安装">安装</a> · <a href="#本地测试">本地测试</a> · <a href="skills/academic-reference-verifier/SKILL.md">核查流程</a></p>

# Academic Reference Verifier · 学术参考文献核查

[![Offline tests](https://github.com/isYangDeng/academic-reference-verifier/actions/workflows/tests.yml/badge.svg)](https://github.com/isYangDeng/academic-reference-verifier/actions/workflows/tests.yml) · [核查清单与来源](skills/academic-reference-verifier/references/coverage.md) · [回归测试](tests/test_coverage.py)

**DOI 能打开，指向的却可能是另一篇论文。** 这个 Codex 技能会逐条核对作者、题名、发表信息和 DOI，查找预印本对应的正式版本，并检查 LaTeX 排版后的参考文献。

默认只读。明确要求修复时，代理只修改本次使用的 `.bib`，保留每个引用键和条目总数，正文、模板与编译产物保持原样。

## 安装

已安装 Node.js 的用户可以在终端通过 [Skills CLI](https://github.com/vercel-labs/skills) 安装。

```sh
npx skills add isYangDeng/academic-reference-verifier --skill academic-reference-verifier -a codex -g
```

也可以下载仓库，将 [academic-reference-verifier 文件夹](skills/academic-reference-verifier) 复制到 `~/.agents/skills/`。检查路径应为 `~/.agents/skills/academic-reference-verifier/SKILL.md`。详见 [Codex 技能目录说明](https://developers.openai.com/codex/skills/)。

在 Codex 中打开论文项目，发送以下任意一条指令。

| 使用场景 | 直接复制到 Codex |
| --- | --- |
| 首次检查 | `$academic-reference-verifier 用中文汇报。` |
| 投稿前修复 | `$academic-reference-verifier AUDIT_AND_FIX 这是投稿前的初稿。直接修改 bib，更新已确认的正式发表版本，并复核所有修改。` |
| 录用后校样 | `$academic-reference-verifier AUDIT_ONLY 对照录用版本检查校样，单列版本变化，不改文件。` |
| 保密项目 | `$academic-reference-verifier 仅离线检查格式和引用键，禁止联网。` |

## 它会怎样处理常见问题？

| 发现 | 判断依据 |
| --- | --- |
| DOI 对应另一篇文章 | 对照题名、作者顺序和出版社记录，先确认原本要引用的论文 |
| 预印本发表后改了标题 | 对照摘要、方法、作者和官方记录，无法确认时保留原条目 |
| 模型名称在 PDF 里变成小写 | 检查排版结果，只给需要保留大小写的词加花括号，例如 `{PrismNet}` |
| CVF 和 IEEE 页码不同 | 核查具体版本，保留合理且一致的页码体系 |
| 修改后文献总数相同 | 比较每个引用键及出现次数，发现等量替换和误删 |

报告会区分已修复项、修改建议及证据不足的条目，附上来源。条件允许时，代理会在临时目录中编译并对比页数，说明第二轮采用了独立审查还是自查。[查看详细判断规则](skills/academic-reference-verifier/references/verification.md)。

## 本地测试

克隆仓库或[下载完整源代码](https://github.com/isYangDeng/academic-reference-verifier/archive/refs/heads/main.zip)，在仓库根目录运行以下命令。需要 Python 3.10 或以上版本，无需安装第三方 Python 包。Windows 可将 `python3` 换成 `py`。

```sh
python3 -B -m unittest discover -s tests -v
```

[原始样例](examples/before.bib) 使用两条虚构文献，测试时无需联网。

```sh
python3 -B skills/academic-reference-verifier/scripts/check_bib.py examples/before.bib
```

```text
2 entries | 2 unique keys | 2 review items
  reed2025: PAGE.DASH check page range
  moss2024: repeated doi with reed2025
```

第一条的页码范围需要检查，第二条复用了第一条的 DOI。这一步预期返回 **1**。下面用[修正后的样例](examples/after.bib)验证引用键有没有变化。

```sh
python3 -B skills/academic-reference-verifier/scripts/check_bib.py examples/after.bib --baseline examples/before.bib
```

```text
2 entries | 2 unique keys | 0 review items
  moss2024: confirm changed doi against original
Keys unchanged
```

返回 **0** 表示本地检查没有发现可疑项。返回 **2** 表示读取、解析或参数出错，或发现引用键变化。加上 `--json` 可查看包含原始字段的清单。

示例中的引用键保持不变，但同一引用键下的 DOI 发生了变化。即使本地格式检查没有发现问题，仍需确认新 DOI 指向原本要引用的论文。

### 复现四组容易漏掉的问题

```sh
python3 -B skills/academic-reference-verifier/scripts/check_bib.py examples/edge-cases.bib
```

[虚构样例](examples/edge-cases.bib) 包含四条记录，预期得到八条提示，涉及机构名保护、页码截断、作者重复、术语大小写、出版系列拼写、缺失卷号和页码、网站缺少日期。工具不会猜测缺失的信息。

| 场景 | 操作 | 复核重点 |
| --- | --- | --- |
| 引用键与正文一致性 | 在本地扫描命令后加 `--aux main.aux --aux chapter.aux` | 将指定编译记录与单个文献库对照，识别别名和通配符。多个文献库需合并判断。 |
| DOI 核查 | `python3 -B skills/academic-reference-verifier/scripts/doi_record.py DOI --bib refs.bib` | 比较作者、标题、年份、卷期、页码和出版物。到出版商页面确认更正或撤稿通知。 |
| arXiv 正式发表状态 | `python3 -B skills/academic-reference-verifier/scripts/arxiv_record.py ARXIV_ID` | 查询 [arXiv 记录](https://info.arxiv.org/help/api/user-manual.html) 中的出版线索。没有 DOI 时仍需查正式会议录。 |

请将占位符替换为公开标识符。arXiv 请求按顺序执行，间隔至少三秒。联网脚本只发送指定的标识符，自动化测试不访问网络。

## 核查范围与隐私

- **本地脚本**只读 UTF-8 文件，检查重复项、常见语法和页码问题。涉及宏、字符串定义及字段继承时，需要用原项目的 BibTeX 或 Biber 验证。
- **联网核查**需要代理具备网页访问能力。[DOI 脚本](skills/academic-reference-verifier/scripts/doi_record.py) 每次只向 [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) 查询一个公开 DOI，加上 `--bib refs.bib` 可在本地比较题名和作者姓氏顺序。代理也可能搜索公开题名及作者，保密条目请保持离线。
- **排版复核**需要原项目的 TeX 环境和 PDF 阅读工具。缺少条件时，报告会说明哪些内容未能验证。

脚本本身不写入文献库，修改由代理按你的指令执行。离线测试通过不能证明文献真实。正文论断是否得到所引论文的支持，需要另做原文核查。

遇到误报时，欢迎通过 [Issues](https://github.com/isYangDeng/academic-reference-verifier/issues) 提供最小虚构样例、参考文献样式、预期和实际结果。请勿提交未发表论文、私人笔记或个人信息。
