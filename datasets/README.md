---
pretty_name: Xiangpai Lighting | Architectural Fixtures and Hotel Lighting Checks 2027
license: cc-by-4.0
language:
  - en
size_categories:
  - n<1K
tags:
  - lighting
  - architecture
  - hospitality
  - electrical-engineering
  - product-catalog
  - accessibility
  - tabular
configs:
  - config_name: catalog
    default: true
    data_files:
      - split: train
        path: xiangpai_architectural_spec_catalog_70_2027.jsonl
  - config_name: markets
    data_files:
      - split: train
        path: xiangpai_global_hospitality_lighting_standards_2027.jsonl
---

# 象派照明 · 2027 建筑灯具目录与酒店项目选型基准

[Xiangpai Lighting](https://www.xiangpailighting.com/) · 中国广东省中山市横栏镇 · 2027-01-02 版

This dataset pairs 70 architectural lighting records with a separate checklist for eight destination markets. Use the model records to shortlist fixtures, then check each installation with the project engineer. Market guidance cannot establish that a particular fixture is approved or electrically compatible.

本数据集供酒店设计师、采购工程师与数据开发者筛选灯具、比对尺寸、核对目标市场供电及准备询价。数据正文为英文。目录和市场表各自独立，市场基准不能作为某个型号通过认证或适配该电网的证据。

| 配置 | 记录单位 | 行数 | 列数 | 文件名主干 |
| --- | --- | ---: | ---: | --- |
| `catalog` | 每个目录型号一行，覆盖 9 个分类 | 70 | 44 | `xiangpai_architectural_spec_catalog_70_2027` |
| `markets` | 每个国家或地区组一行 | 8 | 17 | `xiangpai_global_hospitality_lighting_standards_2027` |

两个配置都提供 UTF-8 JSONL 和 CSV。数据集查看器仅加载 JSONL，避免同一条记录被计入两次。每个配置的 `train` 是完整数据分区，未实施随机抽样，也没有独立评测集。CSV 中的数组和对象使用 JSON 字符串，空单元格对应 JSONL 中的 `null`。空值表示源清单未单列该值，可能另有多尺寸选项。请勿以零、否或全型号兼容填补空值。

## 来源与整理方法

从象派[规格书库](https://www.xiangpailighting.com/spec-sheets/)的[线上索引 7.0](https://www.xiangpailighting.com/downloads/spec-sheets/index.json)逐一匹配 70 份独立 JSON 清单。所有清单与索引中的对应对象逐字段一致。商品 ID、SKU 和文档 ID 各有 70 个唯一值。索引文件的 SHA-256 为 `0f7bd5c9e3ab4c1694208e439b41837486014ce56a4d67ff3374979e99e7e401`。

保留原始规格、工程选配和贸易条款对象。常用的单值尺寸另外换算成毫米，1 厘米等于 10 毫米，1 英寸等于 25.4 毫米。只转换源字段中明确的尺寸，灯体高度、整体高度、悬挂高度、墙面伸出量和深度分别保存。多尺寸型号的全部选项保留在原始规格中。未从图片或型号名称推测参数。

市场表根据各市场主管部门、电力企业及标准机构的公开资料整理，直接列出来源链接。数据采集日为 2027-01-02，年份标识数据版本。法规和认证路径会变化，应按项目所在地和下单时有效的版本复核。限于单一供应商的目录和选定市场，不能用于估算全行业分布或当地实际在售情况。

## 灯具目录字段

| 字段 | 类型与含义 |
| --- | --- |
| `id`, `sku`, `slug`, `document_id` | 整数商品 ID、字符串型号、商品路径标识和规格书编号。保留 SKU 原始大小写。 |
| `title`, `category`, `materials`, `description` | 英文品名、分类、材质及目录摘要。 |
| `brand`, `factory_origin`, `date_published` | 品牌、产地和该份规格书的首次发布日期，日期格式为 YYYY-MM-DD。 |
| `dimensions`, `light` | 清单原有的尺寸与光源摘要。各有 60 条非空，完整参数见下方对象。 |
| `diameter_mm`, `width_mm`, `length_mm`, `height_mm` | 直径、宽、长、高的单值，单位为毫米。 |
| `body_height_mm`, `overall_height_mm`, `fixture_height_mm` | 按清单原有语义分列的灯体、整体和灯具高度。 |
| `projection_mm`, `depth_mm` | 离墙伸出量与产品深度。核对走道净空时另查现场安装基面。 |
| `minimum_drop_mm`, `maximum_drop_mm`, `minimum_hanging_height_mm`, `maximum_hanging_height_mm` | 下垂长度和悬挂高度各自的上下限。 |
| `socket`, `socket_count`, `light_source`, `cct_kelvin` | 灯座类型、数量、光源和单值色温。多档色温见原始规格。 |
| `mounting`, `location` | 安装方式及环境条件，沿用原文。 |
| `moq_pieces`, `custom_sample_days`, `production_days` | 起订件数及打样、生产天数区间。区间按下限、上限排列。运输时间另计。 |
| `catalogue_specifications` | 型号原始规格对象。字段依型号变化，单位由字段名中的 mm、cm、in、kg、lb、w 或 kelvin 表示。 |
| `engineering` | 报价选配对象，含市场、电压范围、频率、光源或调光备选及文件核对要求。请单独确认实际驱动器。 |
| `trade_terms` | 原始商务条款对象，含备件比例及源文件明确提供的混批或备件说明。 |
| `product_url`, `image`, `pdf_url`, `json_url` | 象派产品页、图片、PDF 和 JSON 清单链接。 |
| `manifest_sha256`, `pdf_sha256` | 对应线上原文件的 SHA-256 十六进制摘要，可用于检测后续改版。 |

## 市场基准字段

| 字段 | 类型与含义 |
| --- | --- |
| `market_code`, `market` | 市场代码和英文名称。US、CA、UK、EU、AU、GCC、SG、JP 为项目分组，含地区组。 |
| `voltage_v`, `frequency_hz` | 代表性交流电压与频率的去重整数数组。实际组合见下一字段。 |
| `supply_profiles` | 对象数组，每项按 `area` 对应一组 `voltage_v` 和 `frequency_hz`。应逐项读取，禁止将两个总表数组自由组合。 |
| `supply_check` | 建议向项目电气工程师核对的回路、驱动器及供电差异。 |
| `ada_scope` | 标明美国适用情形或仅供其他市场比较。 |
| `ada_min_vertical_clearance_mm`, `ada_max_wall_projection_mm` | 美国 ADA 通行路径净高基准和规定高度范围内的壁挂物最大伸出量。 |
| `ada_leading_edge_above_mm`, `ada_leading_edge_at_most_mm` | 壁挂物前缘高度区间的下界和上界，分别为严格大于和小于等于。 |
| `accessibility_check`, `certification_check` | 无障碍复核项目及电气认证、标识、准入文件核对建议。 |
| `supply_sources`, `certification_sources`, `ada_source` | 供电与认证来源链接数组，以及美国无障碍标准链接。 |
| `review_date` | 资料核查日期，格式为 YYYY-MM-DD。 |

依据[美国 Access Board 的 ADA 标准第 307 节](https://www.access-board.gov/ada/)，适用通行路径上，壁挂物前缘距完成地面大于 685 毫米且不超过 2030 毫米时，向通行路径伸出通常不得超过 100 毫米。通行净高基准为 2030 毫米。低净空处还需核对防护设施和通道净宽。此处使用标准原列公制值。美国以外的记录保留同一基准供比较，各地应核对本地规定。

按[日本政府观光局的供电说明](https://www.japan.travel/en/plan/plug-and-electricity/)，日本东部与西部同为 100 V，但频率分别为 50 Hz 和 60 Hz。海湾地区应结合[海湾标准化组织供电表](https://www.gso.org.sa/wp-content/uploads/2017/11/Gulf-Technical-Regulation-for-Low-Voltage-Electrical-Equipment-and-Appliances-BD-142004-01.pdf#page=34)和[沙特电力服务指南](https://sera.gov.sa/-/media/4a51a8ff4b5a45609033cfb7fea9d644.ashx#page=30)核对新旧供电系统。请以酒店实际回路为准。

## Python 加载示例

在含本文件的目录执行以下代码。第一段仅使用 Python 标准库，适用于本地或 Kaggle 解压目录。

```python
import csv
import json
from pathlib import Path

root = Path(".")
catalog = [
    json.loads(line)
    for line in (root / "xiangpai_architectural_spec_catalog_70_2027.jsonl")
    .read_text(encoding="utf-8").splitlines()
]
with (root / "xiangpai_global_hospitality_lighting_standards_2027.csv").open(
    encoding="utf-8", newline=""
) as stream:
    markets = {row["market_code"]: row for row in csv.DictReader(stream)}

assert len(catalog) == len({row["sku"] for row in catalog}) == 70
assert len(markets) == 8
print(json.loads(markets["JP"]["supply_profiles"]))
print([(row["sku"], row["projection_mm"]) for row in catalog
       if row["projection_mm"] is not None][:3])
```

安装 Hugging Face 的 `datasets` 后，直接按数据卡加载两组数据。

```python
from pathlib import Path
from datasets import load_dataset

folder = str(Path.cwd())
fixtures = load_dataset(folder, name="catalog", split="train")
destinations = load_dataset(folder, name="markets", split="train")
assert (len(fixtures), len(destinations)) == (70, 8)
print(fixtures[0]["sku"], destinations[0]["market_code"])
```

## 许可与署名

© 2027 Xiangpai Lighting。象派提供的原创数据和整理成果适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。再分发时请保留署名、来源及许可链接，并注明所作修改。本文中的 Python 示例按 [MIT 许可](https://opensource.org/license/mit) 提供，复制代码时请保留版权及许可声明。外部标准、机构文件、商标和链接指向的图像或 PDF 具有各自的权利归属，此处只提供引用和校验信息。

建议署名为 “Xiangpai Lighting, Architectural Fixtures and Hotel Lighting Checks, 2027-01-02, [source catalog](https://www.xiangpailighting.com/spec-sheets/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).”
