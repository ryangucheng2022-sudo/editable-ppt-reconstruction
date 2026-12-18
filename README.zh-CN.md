# editable-ppt-reconstruction

[English](README.md)

面向 AI Agent 的**现场投影照片与讲授录音还原全可编辑 PPT** 技能包与验收工具链：从会议现场拍摄的 PPT 照片、屏幕截图及录音/转写稿中，重建**全可编辑、视觉高保真、页序可追溯**的 `.pptx` 演示文稿与中文结构化讲授纪要。

> **核心原则**：把原始照片、录音与转写视为证据，交付可继续编辑的 PPTX，而不是“把照片贴进 PPT 当背景”。

## 核心能力

- **输入盘点与透视误裁防护**：只读保护原始素材；识别自动透视校正把 Logo/单张卡片误裁成整页的红旗信号。
- **一对多证据映射（`slide_id`）**：将同页多张照片、局部特写与多段录音精确关联到同一逻辑页，标注高/中/低置信度与「待确认」项。
- **全对象可编辑交付**：文字、表格、流程图节点/连接线与图表必须为原生可编辑对象；图片素材显式标注来源角色（`extracted-original` / `official-replacement` / `generated-substitute`）。
- **防丢字视觉预览 PDF 构建器（`scripts/build_visual_pdf.py`）**：当无头办公套件导出 PDF 出现中文字体缺失/乱码时，基于已视觉验收的连续编号 PNG（`1..N`）生成视觉预览 PDF，并校验纵横比、缺页/重页与 SHA-256 清单（同时保留 `.pptx` 作为唯一可编辑母版）。
- **配套品牌蒸馏工具**：需要从已有母版提取并固化可复用品牌 PPT 视觉规范时，可搭配 [`ppt-skill-forge`](https://github.com/ryangucheng2022-sudo/ppt-skill-forge) 使用。

## 目录结构

```text
editable-ppt-reconstruction/
├── SKILL.md                              # 技能主指令与交付契约
├── VERSION                               # 1.0.0
├── agents/openai.yaml                    # Agent 接口元数据
├── references/reconstruction-playbook.md # 8 步详细操作手册与 1:1 QA 口径
├── scripts/build_visual_pdf.py           # 连续页面 PNG -> 视觉预览 PDF + SHA-256 清单
└── tests/test_build_visual_pdf.py        # 离线单元测试
```

## 快速开始

### 安装为 Agent Skill

```bash
git clone https://github.com/ryangucheng2022-sudo/editable-ppt-reconstruction.git \
  ~/.codex/skills/editable-ppt-reconstruction
```

### 从已校验的页面 PNG 生成视觉预览 PDF

需要 `reportlab`（`pip install reportlab`）：

```bash
python3 scripts/build_visual_pdf.py \
  ./slides_png ./preview.pdf \
  --expected-count 12 \
  --title "课程还原视觉预览"
```

将生成 `preview.pdf` 及 `preview.pdf.manifest.json`（含逐页 SHA-256 与尺寸校验信息）。

## 本地测试

```bash
python3 -m unittest discover -s tests -v
```

## 开源协议

MIT License，详见 [LICENSE](LICENSE)。
