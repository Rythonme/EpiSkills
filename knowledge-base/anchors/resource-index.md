# 精选资源索引

> 从原清单 200+ 条中精选，仅保留与 P0/P1 决策卡及用户核心方向直接相关者。
> 来源编号为原清单编号（A1/B5/C7...），可回查 `docs/source-GitHub科研资源检索清单_20261130.html`。
> 快照日期：2026-11-30。stars 为动态值，仅供选型参考。

## 1. 贝叶斯疾病制图与小区域估计 → 锚定 MC-011/MC-012

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| B1 | hrue/r-inla | CRAN | R/C | MIT | BYM2 时空疾病制图核心 |
| B8 | inlabru-org/inlabru | 132 | R | 见仓库 | INLA 生态：SPDE/LGCP、空间协变量 |
| B5 | ConnorDonegan/geostan | 83 | R/Stan | GPL-3 | 贝叶斯空间分析轻量路线 |
| B19 | NellyRo/nigeria-bayesian-spatial-epi | 0 | Python | MIT | PyMC BYM2 小域估计 + LISA，可复现 |
| B7 | rudeboybert/SpatialEpi | 34 | R | GPL | 聚簇检验、教学基础 |
| B6 | spatialstatisticsupna/bigDM | 18 | R | 见仓库 | 高维可扩展疾病制图 |
| F18 | michelacameletti/...R-INLA | 15 | R | 见仓库 | INLA 教材代码与数据 |

## 2. 时空监测与 Rt 估计 → 锚定监测简报场景、P2

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| A1 | epiforecasts/EpiNow2 | 140 | R/Stan | Other | 实时 Rt、nowcasting，态势感知标配 |
| A11 | epinowcast/epinowcast | 67 | R/Stan | MIT | 模块化贝叶斯监测、报告延迟校正 |
| A2 | mrc-ide/EpiEstim | 108 | R | GPL-2/3 | 时变再生数经典工具 |
| A6 | cran/surveillance | CRAN | R | GPL-2 | hhh4/twinstim/twinSIR，含 RKI 数据 |
| A39 | phac-nml-phrsd/ern | 6 | R | 见仓库 | 加拿大官方 Rt 实现 |
| A20 | epistorm/RtEval | 9 | HTML | 见仓库 | Rt 工具系统评估，选型参考 |
| A17 | denisecammarota/endemic.channels | 1 | R | 见仓库 | 季节性基线（HFRS 直接可用） |

## 3. 空间自相关 / 热点探测 → 锚定 MC-011

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| C15 | rohans11/metabolic-trends | 0 | Python | 见仓库 | Moran's I/LISA 全流程模板 |
| C20 | foadnamjoo/sampling-region-scan | 1 | Python | 见仓库 | 区域扫描统计，比 FlexScan 快约 3000× |
| C21 | spatial-epidemiology/spatial-epidemiology | 0 | Python | 见仓库 | 生产级 GIS 自动化 + 差分隐私 |
| C18 | t-pollington/tau-statistic-speedup | 1 | C++ | 见仓库 | tau 统计量，Scan 轻量替代 |
| E20 | ynganatra/houston-census-tract-analysis | 0 | Jupyter | 见仓库 | 慢病 tract 级空间聚类模板 |

## 4. 多尺度局部回归（MGWR / GNNWR） → 锚定健康不平等、环境暴露

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| C7 | pysal/mgwr | 432 | Python | BSD-3 | MGWR 多尺度带宽核心 |
| D14 | zjuwss/gnnwr | 200 | Python | 见仓库 | GNNWR / GTNNWR，AI 版 GWR |

## 5. 健康不平等测度 → 锚定 EpiStack 不平等层、政策场景

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| E6 | WHOequity/healthequal | 3 | R | 见仓库 | WHO 官方 SII/CI/斜率指数 |
| E7 | brechtdv/rineq | 6 | R | GPL-3 | 集中指数、回归分解 |
| E1 | robert-koch-institut/German_Index...GISD | 16 | R | 见仓库 | 剥夺指数构建模板 |
| E18 | knowlab/daindex | 3 | Python | 见仓库 | 数据/AI 诱导的不平等（新视角） |

## 6. 医疗可达性 / 服务区 → 锚定政策评估场景

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| E25 | rajibhossain26/healthcare-access | 0 | Python | 见仓库 | 2SFCA/高斯 2SFCA/引力模型全家桶 |
| E27 | rubendelblanco/city-access-equity | 0 | Python | MIT | 3SFCA + 选址优化 + 交互地图 |
| C1 | gboeing/osmnx | 5.9k | Python | MIT | 路网/设施下载，可达性基础 |
| C12 | graphhopper/graphhopper | 6.8k | Java | 见仓库 | OSM 路由引擎，等时圈 |

## 7. 行为暴露 / 活动空间 → 锚定行为地理方向

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| E9 | DMParker1/activity-spaces | 0 | R | 见仓库 | GPS 轨迹/活动空间纳入空间流病 |
| E10 | mplanta-lab/bufferscape | 0 | R | 见仓库 | 缓冲区土地利用构成，暴露评估 |
| E15 | SEEG-Oxford/movement | 21 | R | 见仓库 | 疾病建模移动/活动数据分析 |
| E5 | geowieland/diffindiff_official | 3 | Python | 见仓库 | DID 政策评估 |

## 8. GeoAI 暴露制图 → 锚定环境健康、P2

| 来源 | 资源 | stars | 语言 | 许可证 | 用途 |
|---|---|---|---|---|---|
| D10 | torchgeo/terratorch | 868 | Python | MIT | 地理基础模型微调 |
| D3 | opengeos/segment-geospatial | 4.2k | Python | MIT | SAM 分割地理数据，建成环境提取 |
| D30 | DPIRD-DMA/OmniWaterMask | 50 | Python | 见仓库 | 水体/湿地提取（媒介栖息地） |
| E2 | harmonize-tools/land4health | 7 | R | 见仓库 | 遥感 zonal stats 对接传染病数据 |

## 9. 方法学警示（高价值，锚定"常见误用"字段）

| 来源 | 资源 | stars | 关键警示 |
|---|---|---|---|
| D32 | kerner-lab/earthshift | 42 | GFM 在 5 类分布偏移下域外泛化平均低约 20% |
| D34 | shourya0mehta/cross-region-crop-yield-benchmark | 0 | 区域划分方式会翻转跨区基准赢家（泄漏控制） |
| D33 | thesantoshpant/auditing-geofm-evaluation | 1 | 评测口径（标签代理/冻结 vs 微调）改变结论 |
| A20 | epistorm/RtEval | 9 | 不同 Rt 软件结果需对照，不可盲信单一实现 |

## 10. 健康统计底座 / 教学 → 锚定基础技能层

| 来源 | 资源 | stars | 语言 | 用途 |
|---|---|---|---|---|
| F1 | pzivich/zEpid | 159 | Python | 队列/病例对照分析 |
| F7 | theislab/ehrapy | 374 | Python | EHR 数据分析框架 |
| F8 | msberends/AMR | 118 | R | 抗菌药物耐药标准化 |
| F10 | epiverse-trace/epiparameter | 39 | R | 流行病学参数库（serial interval 等） |
| F23 | snovaisg/ICD-Mappings | 47 | Python | ICD 编码多向映射 |
| F13 | MaxMLang/spatial-epi-101 | 0 | R | 空间流行病学 R 课程 |

---

## 沉淀原则说明

- **未纳入**：纯高星通用 GIS 底座（geopandas/kepler/Cesium 等）、awesome 列表类、COVID 仪表盘类——这些与决策规则无直接关系，需要时回查原清单。
- **保留来源编号**：每条可从原清单定位，避免二次检索。
- **许可证字段**：商业用途前须核对上游最新 LICENSE，本表仅为 2026-11-30 快照。
