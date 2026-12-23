# 拒答复查与事件过滤消融

49 道定向回归题，三种检索各 49 条。每题各方案固定同一份原始前五条证据。总计 147 个配对样本，跨检索存在重复问题。

复查只在明确拒答后触发一次，要求从原文提取最短充分答案，仍允许拒答。过滤由相同的 Qwen3.5-35B-A3B 选择与人物、动作、对象、意图和时间匹配的发言，保留原排序。未选中时回退到原证据。组合先过滤再回答，若拒答则基于过滤后的证据复查。

新增误答指原本答对或拒答，后来给出判错的实质回答。原本答错变为另一错误单列。退步包括原本答对变为误答或拒答，两列有重叠。

## 冻结 v0.8 对照

|子集|方案|答对|准确率|拒答|改善|退步|新增误答|其中拒答转错|错换错|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|all|baseline|76/147|51.70%|56|0|0|0|0|0|
|all|retry|118/147|80.27%|9|42|0|5|5|0|
|all|filter|90/147|61.22%|43|35|21|7|3|4|
|all|both|121/147|82.31%|9|52|7|10|5|4|
|refusal|baseline|57/114|50.00%|56|0|0|0|0|0|
|refusal|retry|99/114|86.84%|9|42|0|5|5|0|
|refusal|filter|64/114|56.14%|43|27|20|6|3|1|
|refusal|both|95/114|83.33%|9|44|6|9|5|1|
|interference|baseline|19/33|57.58%|0|0|0|0|0|0|
|interference|retry|19/33|57.58%|0|0|0|0|0|0|
|interference|filter|26/33|78.79%|0|8|1|1|0|3|
|interference|both|26/33|78.79%|0|8|1|1|0|3|
|Graph|baseline|27/49|55.10%|18|0|0|0|0|0|
|Graph|retry|37/49|75.51%|5|10|0|3|3|0|
|Graph|filter|28/49|57.14%|17|4|3|1|1|3|
|Graph|both|38/49|77.55%|6|11|0|2|2|3|
|GraphRerank|baseline|33/49|67.35%|15|0|0|0|0|0|
|GraphRerank|retry|46/49|93.88%|2|13|0|0|0|0|
|GraphRerank|filter|31/49|63.27%|14|11|13|3|1|0|
|GraphRerank|both|42/49|85.71%|2|12|3|4|2|0|
|Rerank|baseline|16/49|32.65%|23|0|0|0|0|0|
|Rerank|retry|35/49|71.43%|2|19|0|2|2|0|
|Rerank|filter|31/49|63.27%|12|20|5|3|1|1|
|Rerank|both|41/49|83.67%|1|29|4|4|1|1|

## 统一盲审复核

|子集|方案|答对|准确率|拒答|改善|退步|新增误答|其中拒答转错|错换错|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|all|baseline|75/147|51.02%|56|0|0|0|0|0|
|all|retry|118/147|80.27%|9|43|0|4|4|0|
|all|filter|96/147|65.31%|43|39|18|2|1|4|
|all|both|127/147|86.39%|9|56|4|5|3|4|
|refusal|baseline|55/114|48.25%|56|0|0|0|0|0|
|refusal|retry|98/114|85.96%|9|43|0|4|4|0|
|refusal|filter|69/114|60.53%|43|31|17|1|1|1|
|refusal|both|100/114|87.72%|9|48|3|4|3|1|
|interference|baseline|20/33|60.61%|0|0|0|0|0|0|
|interference|retry|20/33|60.61%|0|0|0|0|0|0|
|interference|filter|27/33|81.82%|0|8|1|1|0|3|
|interference|both|27/33|81.82%|0|8|1|1|0|3|
|Graph|baseline|27/49|55.10%|18|0|0|0|0|0|
|Graph|retry|38/49|77.55%|5|11|0|2|2|0|
|Graph|filter|29/49|59.18%|17|5|3|0|0|3|
|Graph|both|39/49|79.59%|6|12|0|1|1|3|
|GraphRerank|baseline|33/49|67.35%|15|0|0|0|0|0|
|GraphRerank|retry|45/49|91.84%|2|12|0|1|1|0|
|GraphRerank|filter|33/49|67.35%|14|11|11|1|1|0|
|GraphRerank|both|44/49|89.80%|2|12|1|2|2|0|
|Rerank|baseline|15/49|30.61%|23|0|0|0|0|0|
|Rerank|retry|35/49|71.43%|2|20|0|1|1|0|
|Rerank|filter|34/49|69.39%|12|23|4|1|0|1|
|Rerank|both|44/49|89.80%|1|32|3|2|0|1|

## 统一盲审下的新增误答

|题号|检索|方案|原答|新答|参考|
|---:|---|---|---|---|---|
|19|Graph|retry|insufficient information|the beach|beach, mountains, forest|
|19|Graph|both|insufficient information|the beach|beach, mountains, forest|
|156|GraphRerank|retry|insufficient information|Downtown location, natural light, good size, Marley flooring with bounce, and a view by the water.|By the water, with natural light and Marley flooring|
|156|GraphRerank|filter|insufficient information|Jon thinks the ideal dance studio should be downtown, have natural light, be large enough, have a good dance floor with enough bounce, and use Marley flooring.|By the water, with natural light and Marley flooring|
|156|GraphRerank|both|insufficient information|Jon thinks the ideal dance studio should be downtown, have natural light, be large enough, have a good dance floor with enough bounce, and use Marley flooring.|By the water, with natural light and Marley flooring|
|224|Rerank|filter|magical|magical, like air, awesome for expressing yourself and finding happiness, stress fix|magical|
|224|Rerank|both|magical|magical, like air, awesome for expressing yourself and finding happiness, stress fix|magical|
|890|Rerank|retry|insufficient information|Stamford|Connecticut.|
|1167|GraphRerank|both|insufficient information|Jolene finds Seraphim funny and Seraphim loves spending time with Jolene.|comforted|
|1167|Rerank|both|Jolene feels comforted, calm, and peaceful.|Jolene finds Seraphim funny and Seraphim loves spending time with Jolene.|comforted|
|1531|Graph|retry|insufficient information|working together on new music|Music and art|
