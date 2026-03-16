# task1：中英文语料采集、清洗与后续统计准备

## 1. 爬虫工具与数据来源

本实验使用的爬虫工具是 `requests + BeautifulSoup`。

### 英文语料
- 网站来源：Wikipedia 英文站（`https://en.wikipedia.org`）
- 数据类型：英文百科页面正文文本
- 入口种子页：自然语言处理、信息论、人工智能等主题页面
- 抓取方式：从种子页面出发，提取正文段落，并在站内 `/wiki/` 文章链接中继续扩展抓取

### 中文语料
- 网站来源：人民网（`http://www.people.com.cn/` 及其 `politics.people.com.cn`、`society.people.com.cn`、`paper.people.com.cn` 等子域）
- 数据类型：中文新闻报道、专题文章、部分栏目页文本
- 抓取方式：从人民网首页、政治频道、社会频道等入口页出发，抽取正文区域或段落文本，并继续扩展站内链接

## 2. 已实现脚本

### 爬虫脚本
- [src/crawler/crawl_en.py](src/crawler/crawl_en.py)：英文 Wikipedia 爬虫
- [src/crawler/crawl_zh.py](src/crawler/crawl_zh.py)：中文人民网爬虫
- [src/crawler/utils_http.py](src/crawler/utils_http.py)：HTTP 请求、重试、文件写入等公共工具

### 清洗脚本
- [src/preprocess/clean_en.py](src/preprocess/clean_en.py)：英文文本清洗
- [src/preprocess/clean_zh.py](src/preprocess/clean_zh.py)：中文文本清洗
- [src/preprocess/deduplicate.py](src/preprocess/deduplicate.py)：按规范化文本做去重

### 统计脚本
- [src/stats/count_en.py](src/stats/count_en.py)：统计英文语料中的字母、单词频率、概率和熵
- [src/stats/count_zh.py](src/stats/count_zh.py)：统计中文语料中的汉字、中文词频率、概率和熵
- [src/stats/entropy.py](src/stats/entropy.py)：Shannon 熵计算公共函数
- [src/stats/zipf.py](src/stats/zipf.py)：基于英文单词频率验证 Zipf 定律并绘图

### 实验脚本
- [src/experiment/run_scale_experiment.py](src/experiment/run_scale_experiment.py)：按递增样本规模批量生成新样本并重新计算统计结果
- [src/experiment/compare_results.py](src/experiment/compare_results.py)：汇总不同规模实验结果并生成对比分析报告

## 3. 数据清洗方法

### 英文文本清洗
对 Wikipedia 抓取得到的英文文本，主要进行了以下处理：

1. 去除 BOM、`NBSP` 等异常字符；
2. 去除类似 `[1]`、`[2]` 的参考文献编号；
3. 规范英文标点前后的空格，修复抓取后出现的 `word ,`、`( text )` 之类格式；
4. 删除明显无效标题行，例如 `... - Wikipedia`；
5. 删除空行和过短噪声行；
6. 设定最小字符数阈值，过滤清洗后仍过短的无效页面。

### 中文文本清洗
对人民网抓取得到的中文文本，主要进行了以下处理：

1. 清除零宽字符、BOM、全角空白等乱码和隐藏字符；
2. 删除导航栏、页脚、版权声明、举报电话、邮箱、许可证编号等站点噪声；
3. 删除 `PDF下载`、`上一期/下一期`、`人民日报手机报` 等非正文信息；
4. 过滤 `layout/index` 等明显不是文章正文的版面页、索引页；
5. 压缩多余空白，并保留按行组织的正文内容；
6. 设定最小字符数阈值，过滤清洗后仍明显不是正文的页面。

### 去重方法
为避免同一篇文本或高度相同文本重复进入后续统计，额外实现了去重脚本：

1. 将清洗后的文本做空白归一化；
2. 生成 MD5 指纹；
3. 若指纹重复，则视为重复文件并剔除；
4. 输出 `metadata.jsonl` 记录保留项与重复项。

## 4. 运行方式

在 `NLP/task1` 目录下运行：

### 抓取原始语料
- `python src/crawler/crawl_en.py`
- `python src/crawler/crawl_zh.py`

### 清洗语料
- `python src/preprocess/clean_en.py`
- `python src/preprocess/clean_zh.py`

### 去重
- `python src/preprocess/deduplicate.py --input-dir data/cleaned/en --output-dir data/samples/en_dedup`
- `python src/preprocess/deduplicate.py --input-dir data/cleaned/zh --output-dir data/samples/zh_dedup`

### 统计概率与熵
- `python src/stats/count_en.py`
- `python src/stats/count_zh.py`

### 验证 Zipf 定律
- `python src/stats/zipf.py`

### 不同样本规模对比实验
- `python src/experiment/run_scale_experiment.py`
- `python src/experiment/compare_results.py`

默认输出到 [output/tables](output/tables)，包括：
- `en_letter_stats.csv`
- `en_word_stats.csv`
- `en_summary.json`
- `en_zipf_rank_frequency.csv`
- `en_zipf_summary.json`
- `zh_hanzi_stats.csv`
- `zh_word_stats.csv`
- `zh_summary.json`

图像输出到 [output/figures](output/figures)：
- `en_zipf_plot.png`

分规模实验会新建目录，不覆盖原有结果：
- 样本目录：[data/samples/scale_1](data/samples/scale_1)、[data/samples/scale_2](data/samples/scale_2)、[data/samples/scale_3](data/samples/scale_3)
- 输出目录：[output/scale_experiment](output/scale_experiment)

## 5. 目录说明

- `data/raw/en`：英文原始语料
- `data/raw/zh`：中文原始语料
- `data/cleaned/en`：英文清洗后语料
- `data/cleaned/zh`：中文清洗后语料
- `data/samples/*`：去重后或分规模实验用语料

当前已实现：英语字母/单词概率统计、汉字/中文词概率统计、熵计算、英文语料的 Zipf 定律验证。

后续可继续实现：不同样本规模的对比实验。
