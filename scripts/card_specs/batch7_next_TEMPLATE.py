# -*- coding: utf-8 -*-
# Batch 7（预留模板）：MC-201 起 —— 新增卡 spec 模板
#
# 使用方法：
#   1. 从 knowledge-base/pending/ 的已核验候选条目复制字段；
#   2. 取消注释下方 SPECS，按 batch1~6 的 dict 格式填写；
#   3. 运行 python scripts/kb_update.py propose 生成 MC-2xx draft 卡；
#   4. 不要修改本文件顶部注释与格式约定（与 batch1~6 一致，generate_cards.py 直接解析）。
#
# 字段约定：use/no/assume/diag/misuse/anchors 用分号分隔；diag/misuse 每项用 | 分三段。
# 锚点必须先用 anchor_verify.py / citation_round3.py 双源核实，未核实不得填入。

SPECS = [
    # dict(id="MC-201", name="<卡片名>", domain="design_causal",
    #      scenarios="protocol,target-trial",
    #      gist="<一句话判断标准>",
    #      use="<场景1>;<场景2>;<场景3>",
    #      no="<不适用1>;<不适用2>",
    #      assume="<前提1>;<前提2>",
    #      diag="<检查点|怎么查|不过怎么办>;<检查点2|怎么查|不过怎么办>",
    #      misuse="<误用|后果|纠正>;<误用2|后果|纠正>",
    #      anchors="<已核实的引用串1>;<已核实的引用串2>"),
]
