"""Domain-specific Chinese starter templates (XeLaTeX + ctex).

All templates in this module are self-contained, use only packages bundled
with TinyTeX, and have been compiled offline with the bundled engine.
"""
from __future__ import annotations


MCM_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.2cm]{geometry}
\usepackage{amsmath,amssymb,amsthm}
\usepackage{booktabs,tabularx,array}
\usepackage{graphicx}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage{listings}
\usepackage[hidelinks]{hyperref}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 数学建模竞赛论文}
\fancyhead[R]{\small 参赛队号：\underline{\hspace{1.8cm}}}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\captionsetup{font=small,labelsep=quad}
\newtcolorbox{keybox}[1][]{colback=blue!3,colframe=blue!35!black,boxrule=0.6pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\lstset{basicstyle=\ttfamily\small,frame=single,framesep=4pt,breaklines=true,
  columns=fullflexible,numbers=left,numberstyle=\tiny\color{gray}}
\newcommand{\R}{\mathbb{R}}
\title{\textbf{数学建模竞赛论文}\\[4pt]\large 基于多源数据的城市交通流量预测与调度优化}
\author{参赛队号：\underline{\hspace{2.2cm}}\quad 队员：\underline{\hspace{4.8cm}}}
\date{\today}
\begin{document}
\maketitle
\thispagestyle{fancy}

\begin{center}
  {\large\bfseries 摘\quad 要}
\end{center}
针对城市路网流量短时预测精度不足与信号配时僵化的问题，本文建立“数据清洗—特征构造—组合预测—优化调度”的四阶段模型。首先对缺失值与异常值分别采用时间插值和 $3\sigma$ 准则处理；其次构造滞后流量、时段编码与天气哑变量；随后以梯度提升树和季节性差分模型构造加权组合预测，并在滚动时间窗上完成参数标定；最后以平均排队长度与总延误最小为目标建立非线性规划，用遗传算法求解信号配时方案。基于公开示例数据的实验表明，组合模型的平均绝对百分比误差较单一基线下降约 $18\%$，优化配时使主干道平均延误下降约 $12\%$。灵敏度分析说明结果对高峰时段权重和流量扰动具有较好的稳健性。本文模型可推广至应急疏散与公共交通调度场景。

\vspace{0.6em}
\noindent\textbf{关键词：}交通流量预测；组合模型；信号配时；遗传算法；灵敏度分析

\newpage
\tableofcontents
\newpage

\section{问题重述}
\subsection{问题背景}
城市路网的通行效率受流量波动、天气和突发事件共同影响。请用一段话说明问题来源，并给出研究边界（空间范围、时间粒度与数据口径）。

\subsection{需要解决的问题}
\begin{enumerate}
  \item 问题一：在缺失与异常数据并存的条件下，建立短时交通流量预测模型。
  \item 问题二：以预测流量为输入，建立交叉口信号配时优化模型。
  \item 问题三：分析模型对关键参数的灵敏度，并评价其推广能力。
\end{enumerate}

\section{问题分析}
流量序列兼具周期性与随机性，单一模型难以同时刻画两类特征，因此采用线性模型与树模型加权组合。配时优化涉及离散相位与连续绿灯时长，属于混合整数非线性规划，可在给定周期约束下先离散化相位再连续寻优。

\section{模型假设}
\begin{enumerate}
  \item 研究时段内路网拓扑保持不变，不考虑临时封路。
  \item 检测器数据能代表所在路段断面的平均运行状态。
  \item 车辆到达服从时变泊松过程，排队溢出概率较低。
  \item 天气、节假日等外部因素通过哑变量进入模型。
\end{enumerate}

\section{符号说明}
\begin{table}[htbp]
  \centering
  \caption{主要符号及其含义}
  \label{tab:symbols}
  \begin{tabular}{clc}
    \toprule
    符号 & 含义 & 单位 \\
    \midrule
    $y_t$ & 第 $t$ 个时段的断面流量 & 辆/h \\
    $\hat{y}_t$ & 组合模型预测流量 & 辆/h \\
    $w_m$ & 第 $m$ 个基模型的权重 & -- \\
    $g_i$ & 第 $i$ 个相位的有效绿灯时长 & s \\
    $d_i$ & 第 $i$ 个进口道的平均延误 & s \\
    \bottomrule
  \end{tabular}
\end{table}

\section{模型建立与求解}
\subsection{数据预处理}
设原始流量序列为 $\{x_t\}$，采用线性插值补齐短缺口，对超过 $3\sigma$ 的观测按异常值剔除并重新插值：
\begin{equation}
  \hat{x}_t = x_{t-1} + \frac{x_{t+1}-x_{t-1}}{2},\qquad
  \left|x_t-\bar{x}\right|>3s .
  \label{eq:clean}
\end{equation}

\subsection{组合预测模型}
设某基模型对第 $t$ 个时段的预测为 $\hat{y}^{(m)}_t$，组合预测与权重约束为
\begin{align}
  \hat{y}_t &= \sum_{m=1}^{M} w_m \hat{y}^{(m)}_t, \label{eq:combine}\\
  \sum_{m=1}^{M} w_m &= 1,\qquad w_m\ge 0. \label{eq:weight}
\end{align}
权重通过最小化滚动验证集上的均方根误差确定：
\begin{equation}
  \min_{\mathbf{w}}\ \sqrt{\frac{1}{T}\sum_{t=1}^{T}\left(y_t-\hat{y}_t\right)^2}.
\end{equation}

\subsection{配时优化模型}
以周期内总延误最小为目标，决策变量为各相位绿灯时长 $g_i$：
\begin{align}
  \min_{\mathbf{g}}\quad & Z=\sum_{i=1}^{I} d_i(g_i) x_i(g_i) \label{eq:obj}\\
  \text{s.t.}\quad & \sum_{i=1}^{I} g_i + L = C, \label{eq:cycle}\\
  & g_{\min}\le g_i\le g_{\max},\quad i=1,\dots,I, \label{eq:bound}
\end{align}
其中 $C$ 为信号周期，$L$ 为总损失时间。采用实数编码遗传算法求解，种群规模取 40，交叉概率 0.8，变异概率 0.1，迭代 120 代。

\section{模型检验与灵敏度分析}
\begin{table}[htbp]
  \centering
  \caption{示例数据上的预测误差对比（数值仅作版式演示）}
  \label{tab:result}
  \begin{tabular}{lccc}
    \toprule
    模型 & MAE & RMSE & MAPE / \% \\
    \midrule
    历史均值 & 18.6 & 23.4 & 14.2 \\
    季节性差分模型 & 11.9 & 15.8 & 9.1 \\
    梯度提升树 & 10.7 & 14.6 & 8.3 \\
    加权组合模型 & 9.2 & 12.5 & 6.8 \\
    \bottomrule
  \end{tabular}
\end{table}
将高峰权重上调或下调 $10\%$，重新求解式~\eqref{eq:obj}--\eqref{eq:bound}，记录目标函数变化率，并解释结果的稳健区间。

\section{模型评价与推广}
\begin{keybox}[模型优点]
组合预测兼顾周期项与非线性特征；配时模型约束清晰，可直接嵌入滚动调度框架。
\end{keybox}
\begin{keybox}[模型不足]
未考虑突发事件与行人过街需求；参数标定依赖历史数据质量。
\end{keybox}

\section*{参考文献}
\begin{thebibliography}{9}
\bibitem{box2015} Box G E P, Jenkins G M, Reinsel G C, et al. Time Series Analysis: Forecasting and Control[M]. 5th ed. Hoboken: Wiley, 2015.
\bibitem{chen2016} Chen T, Guestrin C. XGBoost: A scalable tree boosting system[C]//Proceedings of the 22nd ACM SIGKDD. New York: ACM, 2016: 785--794.
\bibitem{webster1958} Webster F V. Traffic Signal Settings[R]. Road Research Technical Paper No. 39. London: HMSO, 1958.
\end{thebibliography}

\appendix
\section{附录：核心求解代码}
\begin{lstlisting}[language=Python]
import numpy as np

# Non-negative least squares weights on a rolling window.
def combine_weights(preds, y):
    A = np.asarray(preds, dtype=float)
    b = np.asarray(y, dtype=float)
    w, *_ = np.linalg.lstsq(A, b, rcond=None)
    w = np.clip(w, 0.0, None)
    return w / max(w.sum(), 1e-9)

def objective(g, flow, delay_coef):
    return float(np.sum(delay_coef * flow / np.maximum(g, 1.0)))
\end{lstlisting}
\end{document}
"""

EE_REPORT_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.3cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,siunitx}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 电气与电子技术实验报告}
\fancyhead[R]{\small 2026 年秋季学期}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\captionsetup{font=small,labelsep=quad}
\newtcolorbox{safety}[1][]{colback=orange!4,colframe=orange!55!black,boxrule=0.6pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{\textbf{电气与电子技术实验报告}\\[4pt]\large 一阶 RC 低通滤波器的幅频特性与暂态响应}
\author{姓名：\underline{\hspace{2.4cm}}\quad 学号：\underline{\hspace{2.4cm}}\quad 实验台号：\underline{\hspace{1.6cm}}}
\date{\today}
\begin{document}
\maketitle

\begin{safety}[实验安全提示]
通电前检查接线与电源极性；示波器探头接地夹须接共地端；更换元件前先断开电源并放电，测量时避免双手同时接触带电部位。
\end{safety}

\section{实验目的}
\begin{enumerate}
  \item 测定一阶 RC 低通滤波器的幅频特性与截止频率；
  \item 观察方波激励下的充放电暂态过程，比较时间常数理论值与实测值；
  \item 掌握示波器、函数信号发生器与数字万用表的基本操作。
\end{enumerate}

\section{实验原理}
一阶 RC 低通滤波器的传递函数为
\begin{equation}
  H(\mathrm{j}\omega)=\frac{1}{1+\mathrm{j}\omega RC},
  \qquad \omega_c=\frac{1}{RC},\qquad f_c=\frac{\omega_c}{2\pi}.
  \label{eq:tf}
\end{equation}
幅频特性与相频特性分别为
\begin{equation}
  |H(\mathrm{j}\omega)|=\frac{1}{\sqrt{1+(\omega RC)^2}},\qquad
  \varphi(\omega)=-\arctan(\omega RC).
  \label{eq:bode}
\end{equation}
在截止频率处，幅值下降至通带值的 $1/\sqrt{2}\approx 0.707$（即约 \qty{-3}{\decibel}），相移为 \qty{-45}{\degree}。

\section{实验器材}
\begin{table}[htbp]
  \centering
  \caption{实验器材与主要参数}
  \label{tab:devices}
  \begin{tabular}{lll}
    \toprule
    器材 & 型号 / 规格 & 数量 \\
    \midrule
    函数信号发生器 & 双通道，\qty{0.1}{\hertz}--\qty{5}{\mega\hertz} & 1 台 \\
    数字示波器 & 双通道，\qty{100}{\mega\hertz} & 1 台 \\
    电阻、电容 & \qty{1.00}{\kilo\ohm}、\qty{100}{\nano\farad} & 各 1 只 \\
    面包板与导线 & -- & 若干 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{实验步骤}
\begin{enumerate}
  \item 按图连接 RC 低通电路，确认电源与地线无误后上电。
  \item 输入峰峰值 \qty{2.00}{\volt} 的正弦波，从 \qty{100}{\hertz} 逐点增加至 \qty{10}{\kilo\hertz}。
  \item 记录各频率下输入与输出峰峰值，并计算幅值比与分贝增益。
  \item 改用 \qty{1}{\kilo\hertz} 方波激励，记录上升沿与下降沿波形，读取 $0.632$ 稳态值对应的时间常数。
\end{enumerate}

\section{数据记录与处理}
\begin{table}[htbp]
  \centering
  \caption{幅频特性测量记录（示例数值，请替换为实测数据）}
  \label{tab:freq}
  \begin{tabular}{cccc}
    \toprule
    $f$ / \si{\hertz} & $U_i$ / \si{\volt} & $U_o$ / \si{\volt} & 增益 / \si{\decibel} \\
    \midrule
    100 & 2.00 & 1.97 & -0.13 \\
    500 & 2.00 & 1.82 & -0.82 \\
    1000 & 2.00 & 1.58 & -2.05 \\
    1592 & 1.99 & 1.41 & -3.00 \\
    5000 & 2.00 & 0.61 & -10.31 \\
    \bottomrule
  \end{tabular}
\end{table}
增益由 $G = 20\lg(U_o/U_i)$ 计算。由式~\eqref{eq:tf}，理论截止频率为
\begin{equation}
  f_c=\frac{1}{2\pi RC}
  =\frac{1}{2\pi\times \qty{1.00}{\kilo\ohm}\times \qty{100}{\nano\farad}}
  \approx \qty{1592}{\hertz}.
\end{equation}

\section{误差分析与讨论}
相对误差定义为
\begin{equation}
  E_r=\frac{|x_{\mathrm{meas}}-x_{\mathrm{theo}}|}{x_{\mathrm{theo}}}\times 100\%.
\end{equation}
结合元件容差、示波器采样率、读数分辨力与探头负载效应，说明误差的主要来源，并给出至少两条降低误差的改进措施。

\section{思考题}
\begin{enumerate}
  \item 若将电阻增大为原来的两倍，截止频率与暂态时间常数如何变化？
  \item 为什么测量高阻节点电压时需要关注示波器探头的输入阻抗？
  \item 如何由两级 RC 级联电路获得更陡峭的过渡带，同时避免级间负载效应？
\end{enumerate}

\section{结论}
用三句话总结：测得截止频率与理论值的偏差、方波法得到的时间常数、以及实验中最主要的误差来源。

\end{document}
"""

MED_REPORT_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.4cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,tabularx,array}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 医学与公共卫生研究报告}
\fancyhead[R]{\small \today}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\captionsetup{font=small,labelsep=quad}
\newtcolorbox{note}[1][]{colback=green!3,colframe=green!40!black,boxrule=0.6pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{\textbf{医学与公共卫生研究报告}\\[4pt]\large 社区老年人规律体力活动与抑郁症状的横断面关联研究}
\author{姓名：\underline{\hspace{2.4cm}}\quad 学号 / 工号：\underline{\hspace{2.4cm}}\quad 单位：\underline{\hspace{2.8cm}}}
\date{\today}
\begin{document}
\maketitle

\noindent\textbf{摘要}\quad
\textbf{背景：}说明研究问题的公共卫生意义与现有证据缺口。\quad
\textbf{方法：}采用横断面设计，于 2026 年 3--6 月在某市两个社区便利抽取 60 岁及以上居民，使用标准化问卷收集体力活动与抑郁症状，并以多因素 Logistic 回归估计关联。\quad
\textbf{结果：}报告有效样本量、暴露与结局的检出率，以及调整混杂因素后的比值比（OR）和 95\% 置信区间。\quad
\textbf{结论：}概括关联方向与强度，强调横断面设计不能推断因果，并提出队列验证方向。

\vspace{0.5em}
\noindent\textbf{关键词：}体力活动；抑郁症状；老年人；横断面研究；Logistic 回归

\section{引言}
人口老龄化使抑郁症状的早期识别成为基层卫生服务的重要议题。已有研究提示规律体力活动与较少的抑郁症状相关，但社区老年人样本中的证据仍受到测量工具与混杂控制不一致的限制。本文在统一测量口径下估计二者的关联强度。

\section{资料与方法}
\subsection{研究设计与对象}
本模板采用横断面设计。研究对象的纳入标准为：年龄 $\ge 60$ 岁、在社区居住满 6 个月、能够独立完成问卷；排除标准为：严重认知障碍、急性精神疾病发作期及无法理解知情同意内容者。请报告抽样方法、样本量估算依据与应答率。

\subsection{变量定义}
\begin{table}[htbp]
  \centering
  \caption{主要变量及测量方式}
  \label{tab:vars}
  \begin{tabularx}{\textwidth}{lXl}
    \toprule
    变量 & 定义 / 测量工具 & 类型 \\
    \midrule
    抑郁症状 & 标准化量表总分，按截断值二分类 & 二分类 \\
    体力活动 & 每周中高强度活动分钟数，分为不足 / 达标 & 二分类 \\
    年龄 & 周岁，按 $<70$ 岁与 $\ge 70$ 岁分组 & 分类 \\
    慢性病 & 自报经医生诊断的慢性病种数 & 计数 \\
    \bottomrule
  \end{tabularx}
\end{table}

\subsection{统计分析}
连续变量按分布采用 $\bar{x}\pm s$ 或中位数与四分位数描述，分类变量采用频数与百分比描述。采用多因素 Logistic 回归估计体力活动与抑郁症状的关联：
\begin{equation}
  \operatorname{logit}\bigl(P(Y=1)\bigr)
  = \beta_0 + \beta_1 X + \gamma^{\top} Z,
  \label{eq:logit}
\end{equation}
其中 $Y$ 为抑郁症状，$X$ 为体力活动达标，$Z$ 为年龄、性别、慢性病与睡眠时长等协变量。报告 $\mathrm{OR}=\exp(\beta_1)$ 及其 95\% 置信区间，并说明缺失数据的处理方式与显著性水平（双侧 $\alpha=0.05$）。

\section{结果}
\begin{table}[htbp]
  \centering
  \caption{研究对象基线特征（示例数据，仅作版式演示，须替换为真实数据）}
  \label{tab:baseline}
  \begin{tabular}{lccc}
    \toprule
    特征 & 总体（$n=240$） & 活动达标组 & 活动不足组 \\
    \midrule
    年龄 / 岁 & $68.4\pm 5.2$ & $67.1\pm 4.9$ & $69.8\pm 5.4$ \\
    女性 / $n$（\%） & 132（55.0） & 61（52.6） & 71（56.8） \\
    慢性病数 & $1.4\pm 1.1$ & $1.2\pm 1.0$ & $1.6\pm 1.2$ \\
    抑郁症状 / $n$（\%） & 52（21.7） & 17（14.7） & 35（28.2） \\
    \bottomrule
  \end{tabular}
\end{table}

在调整年龄、性别、慢性病与睡眠时长后，体力活动达标与较低的抑郁症状风险相关（OR 与 95\% CI 请按实际结果填写）。报告粗模型与调整模型的点估计变化，并说明共线性诊断结果。

\section{讨论}
\begin{note}[结果解读]
先概括主要发现，再与既有研究比较一致性，最后解释可能的生物学与行为学机制（如炎症通路、社会参与和睡眠改善）。
\end{note}
讨论应区分统计关联与因果关系，说明反向因果（抑郁症状导致活动减少）的可能性。

\section{局限性}
\begin{enumerate}
  \item 横断面设计无法确立时间先后顺序，不能推断因果。
  \item 便利抽样可能降低样本代表性，外推需谨慎。
  \item 体力活动与抑郁症状均依赖自我报告，存在回忆偏倚与社会期望偏倚。
  \item 未测量部分潜在混杂因素，如社会经济地位与邻里建成环境。
\end{enumerate}

\section*{声明}
\textbf{伦理审查：}本研究方案须经所在机构伦理委员会审查批准（批件号：待填）。\quad
\textbf{知情同意：}所有参与者均签署书面知情同意书。\quad
\textbf{数据可用性：}去标识化数据可在合理请求并经伦理审批后获取。\quad
\textbf{利益冲突：}作者声明不存在利益冲突。\quad
\textbf{作者贡献：}按实际贡献填写研究设计、数据分析与论文撰写分工。

\begin{thebibliography}{9}
\bibitem{who2023} World Health Organization. Physical activity fact sheet[EB/OL]. Geneva: WHO, 2023.
\bibitem{kroenke2001} Kroenke K, Spitzer R L, Williams J B W. The PHQ-9: Validity of a brief depression severity measure[J]. Journal of General Internal Medicine, 2001, 16(9): 606--613.
\bibitem{vonelm2007} von Elm E, Altman D G, Egger M, et al. The Strengthening the Reporting of Observational Studies in Epidemiology (STROBE) statement[J]. Lancet, 2007, 370(9596): 1453--1457.
\end{thebibliography}

\end{document}
"""

LAW_PAPER_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.4cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,tabularx,array}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 法学案例研究论文}
\fancyhead[R]{\small \today}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\captionsetup{font=small,labelsep=quad}
\newtcolorbox{issue}[1][]{colback=red!2,colframe=red!38!black,boxrule=0.6pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{\textbf{法学案例研究论文}\\[4pt]\large 平台用工关系认定中的从属性标准：以典型案例为切入点}
\author{姓名：\underline{\hspace{2.6cm}}\quad 学号：\underline{\hspace{2.6cm}}\quad 专业：\underline{\hspace{2.6cm}}}
\date{\today}
\begin{document}
\maketitle

\noindent\textbf{摘要}\quad 围绕平台用工关系认定这一争议问题，本文以一则虚拟示例案件为分析对象，梳理司法裁判中的人格从属性、经济从属性与组织从属性三项判断要素，比较不同裁判路径的论证结构，并提出类型化认定的完善建议。文章强调：案例信息均为版式演示所用的虚拟材料，不代表任何真实案件或裁判立场。

\vspace{0.5em}
\noindent\textbf{关键词：}平台用工；劳动关系认定；从属性；案例研究；规范分析

\section{问题的提出}
数字经济催生了灵活用工形态，传统“支配性劳动管理”标准在平台场景中面临适用困难。本文要回答的问题是：在算法派单与自主接单并存的条件下，应当如何组织和权衡从属性判断要素？

\section{案情概要}
\noindent\emph{以下当事人、时间线与案号均为虚拟示例，仅用于展示写作结构。}
\begin{table}[htbp]
  \centering
  \caption{示例案件时间线}
  \label{tab:timeline}
  \begin{tabularx}{\textwidth}{lX}
    \toprule
    时间 & 事实梗概 \\
    \midrule
    2025-03 & 甲注册为某平台配送员，签署《合作协议》，约定自备车辆、可自主选择上线时段。 \\
    2025-05 & 平台通过算法派单，规定配送时限与着装规范，并按单结算费用。 \\
    2025-08 & 甲在配送途中发生交通事故，就工伤认定申请确认劳动关系。 \\
    2025-11 & 仲裁机构作出裁决，平台不服并提起诉讼。 \\
    \bottomrule
  \end{tabularx}
\end{table}

\section{争议焦点与规范依据}
\begin{issue}[争议焦点一：人格从属性]
平台通过算法派单、时限考核与惩戒规则对配送过程实施多大程度的控制？该控制是否达到“支配性劳动管理”的程度？
\end{issue}
\begin{issue}[争议焦点二：经济从属性与组织从属性]
报酬结构、生产工具归属与业务组成关系如何影响劳动关系的认定？\footnote{参见示例文献：\emph{平台经济下劳动关系认定的要素重构}，载《示例法学评论》2024 年第 3 期；本注为虚拟引注，仅作格式演示。}
\end{issue}

结合现行法律规范与司法解释，列明适用的规范条文，并区分效力性规定与管理性规定。引用法律文件时请核对现行有效文本与最新修正日期。

\section{规范分析}
\subsection{从属性标准的规范内涵}
从属性判断并非单一要素的机械叠加，而是对控制程度、经济依赖与组织融入的整体评价。请在正文中展示规范解释与案例事实之间的对应关系，避免以结论替代论证。

\subsection{举证责任与审查路径}
主张劳动关系存在的一方通常需就用工事实承担初步举证责任。请结合证据类型（电子派单记录、考核规则、报酬流水与工作装备）说明举证责任的分配及其例外。

\section{类案比较与裁判逻辑评析}
\begin{table}[htbp]
  \centering
  \caption{不同裁判路径的比较（虚拟整理）}
  \label{tab:compare}
  \begin{tabularx}{\textwidth}{lXX}
    \toprule
    路径 & 核心论证 & 局限 \\
    \midrule
    控制标准 & 侧重平台对工作时间、地点与过程的直接控制 & 难以回应算法间接控制 \\
    经济依赖标准 & 侧重收入来源的单一性与议价能力 & 对兼职与多平台从业者解释力不足 \\
    类型化标准 & 区分核心要素与辅助要素综合判断 & 个案裁量空间较大，需细化指引 \\
    \bottomrule
  \end{tabularx}
\end{table}

\section{结论与建议}
围绕争议焦点给出明确结论，并从裁判规则细化、平台信息披露与举证便利化三个方面提出建议。结尾处说明本文的论证限度，避免提出缺乏规范依据的绝对化主张。

\begin{thebibliography}{9}
\bibitem{wang2023} 王某某. 平台用工劳动关系认定的从属性标准研究[J]. 示例法学, 2023, 41(2): 55--70.（虚拟示例文献，仅作格式演示）
\bibitem{li2024} 李某某. 算法管理下劳动过程控制的法律评价[J]. 示例政法大学学报, 2024, 22(4): 101--118.（虚拟示例文献，仅作格式演示）
\bibitem{cao2022} 曹某某. 新就业形态劳动者权益保障的规范路径[J]. 示例社会科学, 2022, 38(6): 88--99.（虚拟示例文献，仅作格式演示）
\end{thebibliography}

\end{document}
"""

ECON_REPORT_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.3cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,tabularx,array}
\usepackage{threeparttable}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 经济与金融分析报告}
\fancyhead[R]{\small \today}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\captionsetup{font=small,labelsep=quad}
\newtcolorbox{risk}[1][]{colback=red!2,colframe=red!42!black,boxrule=0.6pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{\textbf{经济与金融分析报告}\\[4pt]\large 数字普惠金融对县域居民消费水平的影响——基于省级面板数据的实证分析}
\author{姓名：\underline{\hspace{2.6cm}}\quad 学号：\underline{\hspace{2.6cm}}\quad 专业：\underline{\hspace{2.6cm}}}
\date{\today}
\begin{document}
\maketitle

\noindent\textbf{摘要}\quad 本文利用 2015--2024 年省级面板数据，构建双向固定效应模型考察数字普惠金融发展对县域居民消费水平的影响。基准回归表明，数字普惠金融指数每提高 1 个单位，居民人均消费支出显著上升；在更换核心变量度量、缩尾处理与剔除直辖市样本后结论保持稳健。机制检验提示，支付便利化与信贷可得性可能是主要传导渠道。文内数值均为版式演示所用的虚拟结果，撰写论文时须替换为真实数据并完整披露来源与处理过程。

\vspace{0.5em}
\noindent\textbf{关键词：}数字普惠金融；居民消费；面板数据；双向固定效应；稳健性检验

\section{研究背景与问题提出}
扩大内需与促进县域消费是宏观政策的重要议题。数字普惠金融通过降低交易成本与缓解流动性约束影响居民消费决策。本文聚焦两个问题：其一，数字普惠金融是否提升居民消费水平；其二，该影响是否通过支付便利与信贷可得性渠道传导。

\section{数据来源与变量说明}
\begin{table}[htbp]
  \centering
  \caption{变量定义与描述性统计口径}
  \label{tab:data}
  \begin{tabularx}{\textwidth}{lXc}
    \toprule
    变量 & 定义 & 角色 \\
    \midrule
    \texttt{lncons} & 居民人均消费支出（元）取自然对数 & 被解释变量 \\
    \texttt{digi} & 数字普惠金融总指数除以 100 & 核心解释变量 \\
    \texttt{lninc} & 居民人均可支配收入取自然对数 & 控制变量 \\
    \texttt{urban} & 城镇化率（\%） & 控制变量 \\
    \texttt{fiscal} & 地方财政教育支出占 GDP 比重（\%） & 控制变量 \\
    \bottomrule
  \end{tabularx}
\end{table}
数据须说明来源数据库、样本区间、剔除标准与缺失值处理方式，并报告所有变量的均值、标准差与相关系数矩阵。

\section{研究设计}
\subsection{基准模型}
构建双向固定效应模型：
\begin{equation}
  \ln \mathit{cons}_{it}
  = \alpha + \beta\,\mathit{digi}_{it}
  + \gamma^{\top} \mathbf{X}_{it}
  + \mu_i + \lambda_t + \varepsilon_{it},
  \label{eq:fe}
\end{equation}
其中 $i$ 与 $t$ 分别表示省份与年份，$\mu_i$ 为地区固定效应，$\lambda_t$ 为时间固定效应，$\mathbf{X}_{it}$ 为控制变量向量，标准误在省级层面聚类。

\subsection{识别假设与稳健性策略}
系数 $\beta$ 的因果解释依赖于处理变量外生性或控制函数设定正确。通过以下方式检验稳健性：替换核心解释变量、对连续变量进行上下 1\% 缩尾、加入省份线性时间趋势以及剔除直辖市样本。

\section{实证结果}
\begin{table}[htbp]
  \centering
  \caption{基准回归结果（虚拟示例数值，仅作版式演示）}
  \label{tab:reg}
  \begin{threeparttable}
    \begin{tabular}{lccc}
      \toprule
      & (1) & (2) & (3) \\
      变量 & \texttt{lncons} & \texttt{lncons} & \texttt{lncons} \\
      \midrule
      \texttt{digi} & 0.182*** & 0.126*** & 0.109** \\
      & (0.041) & (0.038) & (0.046) \\
      控制变量 & 否 & 是 & 是 \\
      地区固定效应 & 是 & 是 & 是 \\
      时间固定效应 & 是 & 是 & 是 \\
      观测值 & 310 & 310 & 310 \\
      \bottomrule
    \end{tabular}
    \begin{tablenotes}\footnotesize
      \item 注：括号内为省级聚类稳健标准误；***、**、* 分别表示在 1\%、5\%、10\% 水平上显著。
    \end{tablenotes}
  \end{threeparttable}
\end{table}
系数解读应结合变量量纲：由于核心解释变量已除以 100，系数约可解释为指数每上升 100 个单位对应的消费对数变化。请报告经济显著性与置信区间，而不仅依赖显著性星号。

\section{结论与建议}
归纳主要发现，区分统计相关与因果推断，并从支付基础设施、县域金融服务可及性与消费者保护三个方面提出可操作建议。

\section{风险提示与研究局限}
\begin{risk}[风险提示]
本报告仅用于学术写作训练，不构成任何投资建议。示例数据为虚拟生成，不得作为决策依据。
\end{risk}
讨论遗漏变量、反向因果、样本选择与政策外生性等潜在威胁，并说明未来可利用工具变量、准自然实验或微观调查数据加以改进。

\begin{thebibliography}{9}
\bibitem{yao2021} 姚某某, 郭某某. 数字金融、金融素养与居民消费[J]. 示例经济研究, 2021, 56(8): 99--116.（虚拟示例文献，仅作格式演示）
\bibitem{zhang2019} 张某某. 数字普惠金融指数的编制与空间格局[J]. 示例金融研究, 2019, 43(5): 1--17.（虚拟示例文献，仅作格式演示）
\bibitem{angrist2009} Angrist J D, Pischke J S. Mostly Harmless Econometrics: An Empiricist's Companion[M]. Princeton: Princeton University Press, 2009.
\end{thebibliography}

\end{document}
"""

SE_DOC_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.3cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,longtable,tabularx,array}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage{listings}
\usepackage[hidelinks]{hyperref}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 软件工程设计说明书}
\fancyhead[R]{\small 文档版本：V1.0}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\captionsetup{font=small,labelsep=quad}
\lstset{basicstyle=\ttfamily\small,frame=single,framesep=4pt,breaklines=true,columns=fullflexible}
\newcommand{\req}[3]{\textbf{#1} & #2 & #3 \\}
\title{\textbf{软件工程设计说明书}\\[4pt]\large 校园实验预约与设备管理系统}
\author{项目组：\underline{\hspace{3.5cm}}\quad 编写人：\underline{\hspace{2.5cm}}\quad 日期：\underline{\hspace{2.2cm}}}
\date{}
\begin{document}
\maketitle
\thispagestyle{fancy}

\begin{table}[htbp]
  \centering
  \caption{文档信息}
  \label{tab:info}
  \begin{tabular}{lll}
    \toprule
    项目 & 内容 & 备注 \\
    \midrule
    文档名称 & 校园实验预约与设备管理系统设计说明书 & 评审稿 \\
    适用范围 & 需求评审、概要设计、详细设计与验收测试 & 示例文档 \\
    编写依据 & 需求规格说明书、接口约定与现有系统现状调研 & -- \\
    \bottomrule
  \end{tabular}
\end{table}

\begin{table}[htbp]
  \centering
  \caption{修订记录}
  \label{tab:revision}
  \begin{tabular}{clll}
    \toprule
    版本 & 日期 & 修订内容 & 修订人 \\
    \midrule
    V0.9 & 2026-10-08 & 初稿：需求与总体架构 & 项目组 \\
    V1.0 & 2026-10-20 & 补充接口、数据模型与测试计划 & 项目组 \\
    \bottomrule
  \end{tabular}
\end{table}

\section{引言}
\subsection{编写目的}
本文档描述系统的功能需求、非功能需求、总体架构、数据模型、接口设计与测试计划，作为开发、评审与验收的共同依据。文中业务数据与接口示例均为虚拟演示内容。

\subsection{术语与缩写}
\begin{tabularx}{\textwidth}{lX}
  \toprule
  术语 & 说明 \\
  \midrule
  预约单 & 用户针对某一设备与时段提交的占用申请，经审批后生效。 \\
  时间段 & 系统调度的最小可预约单位，默认以 30 分钟为粒度。 \\
  RBAC & 基于角色的访问控制，用于区分学生、教师与管理员权限。 \\
  \bottomrule
\end{tabularx}

\section{需求分析}
\subsection{功能需求}
\begin{table}[htbp]
  \centering
  \caption{功能需求清单}
  \label{tab:fr}
  \begin{tabularx}{\textwidth}{lXc}
    \toprule
    编号 & 需求描述 & 优先级 \\
    \midrule
    \req{FR-01}{用户使用统一身份认证登录，按角色展示功能入口}{高}
    \req{FR-02}{按设备类别与时间段查询可用设备，冲突时段不可提交}{高}
    \req{FR-03}{提交、撤回与审批预约单，并记录状态流转日志}{高}
    \req{FR-04}{管理员维护设备台账、开放时段与黑名单}{中}
    \req{FR-05}{导出预约统计报表，支持按院系与时间段筛选}{中}
    \bottomrule
  \end{tabularx}
\end{table}

\subsection{非功能需求}
\begin{itemize}
  \item 性能：在 300 并发用户下，查询接口的 95 分位响应时间不超过 500 ms。
  \item 可用性：核心预约服务年可用性不低于 99.5\%，支持故障后 15 分钟内恢复。
  \item 安全性：所有接口经身份认证与权限校验，敏感操作留存审计日志。
  \item 可维护性：模块边界清晰，核心业务逻辑单元测试覆盖率不低于 80\%。
\end{itemize}

\section{总体设计}
\subsection{分层架构}
系统采用表示层、应用层、领域层与基础设施层四层结构。表示层负责页面渲染与输入校验；应用层编排用例事务；领域层封装预约冲突检测与状态机规则；基础设施层提供数据库、缓存、消息与统一认证适配。
\begin{table}[htbp]
  \centering
  \caption{模块职责与依赖}
  \label{tab:modules}
  \begin{tabularx}{\textwidth}{lXl}
    \toprule
    模块 & 主要职责 & 依赖 \\
    \midrule
    \texttt{auth} & 登录、令牌校验、角色与权限映射 & 统一认证服务 \\
    \texttt{device} & 设备台账、状态与开放时段管理 & 数据库 \\
    \texttt{booking} & 预约创建、冲突检测、审批状态机 & \texttt{device}、\texttt{audit} \\
    \texttt{report} & 统计汇总与报表导出 & 只读副本 \\
    \bottomrule
  \end{tabularx}
\end{table}

\section{数据模型}
核心实体包括用户、设备、时间段与预约单。预约单通过外键关联用户与设备，并以“设备编号 + 开始时间 + 结束时间”建立唯一约束，防止重复占用。

\begin{lstlisting}[language=SQL]
CREATE TABLE reservation (
  id           BIGINT PRIMARY KEY,
  user_id      BIGINT NOT NULL,
  device_id    BIGINT NOT NULL,
  start_time   TIMESTAMP NOT NULL,
  end_time     TIMESTAMP NOT NULL,
  status       VARCHAR(16) NOT NULL,
  created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_reservation_device_time
  ON reservation (device_id, start_time, end_time);
\end{lstlisting}

\section{接口设计}
\begin{table}[htbp]
  \centering
  \caption{核心 REST 接口}
  \label{tab:api}
  \begin{tabularx}{\textwidth}{llX}
    \toprule
    方法与路径 & 说明 & 主要响应字段 \\
    \midrule
    \texttt{GET /api/devices} & 查询可用设备 & \texttt{id, name, status, slots} \\
    \texttt{POST /api/reservations} & 创建预约单 & \texttt{id, status, createdAt} \\
    \texttt{POST /api/reservations/\{id\}/cancel} & 撤回预约 & \texttt{id, status} \\
    \bottomrule
  \end{tabularx}
\end{table}
所有接口统一返回 JSON，错误响应包含业务错误码、可读消息与请求追踪号；时间字段采用 ISO 8601 格式并明确时区。

\section{测试计划}
\begin{table}[htbp]
  \centering
  \caption{关键测试用例}
  \label{tab:tests}
  \begin{tabularx}{\textwidth}{lXl}
    \toprule
    编号 & 测试场景与预期结果 & 类型 \\
    \midrule
    \req{TC-01}{同一设备同一时段重复预约，应返回冲突错误码并回滚事务}{接口测试}
    \req{TC-02}{普通学生调用设备删除接口，应返回无权限}{权限测试}
    \req{TC-03}{并发提交相邻时间段预约，仅允许一个请求成功}{并发测试}
    \req{TC-04}{网络超时后重试创建请求，应通过幂等键避免重复下单}{可靠性测试}
    \bottomrule
  \end{tabularx}
\end{table}

\section{部署与运维}
说明运行环境、依赖组件、配置项与备份策略；生产环境启用结构化日志与健康检查端点，关键指标包括请求延迟、错误率、数据库连接池占用与预约冲突率。

\section*{参考文献}
\begin{thebibliography}{9}
\bibitem{gamma1994} Gamma E, Helm R, Johnson R, et al. Design Patterns: Elements of Reusable Object-Oriented Software[M]. Reading: Addison-Wesley, 1994.
\bibitem{fielding2000} Fielding R T. Architectural Styles and the Design of Network-based Software Architectures[D]. Irvine: University of California, 2000.
\bibitem{iso25010} ISO/IEC 25010:2011 Systems and software engineering -- Systems and software Quality Requirements and Evaluation (SQuaRE) -- System and software quality models[S]. Geneva: ISO, 2011.
\end{thebibliography}

\end{document}
"""

ENG_DESIGN_ZH = r"""\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.3cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,tabularx,array}
\usepackage{siunitx}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tcolorbox}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small 工程设计计算书}
\fancyhead[R]{\small \today}
\fancyfoot[C]{\small 第 \thepage\ 页}
\setlist{nosep,leftmargin=2em}
\captionsetup{font=small,labelsep=quad}
\newtcolorbox{resultbox}[1][]{colback=blue!2,colframe=blue!35!black,boxrule=0.6pt,arc=2pt,
  left=7pt,right=7pt,top=5pt,bottom=5pt,fonttitle=\bfseries,title=#1}
\title{\textbf{工程设计计算书}\\[4pt]\large 某单层门式刚架轻钢厂房结构设计与校核}
\author{姓名：\underline{\hspace{2.6cm}}\quad 学号：\underline{\hspace{2.6cm}}\quad 班级：\underline{\hspace{2.6cm}}}
\date{\today}
\begin{document}
\maketitle

\section{设计任务与基本条件}
\begin{table}[htbp]
  \centering
  \caption{设计基本参数（课程设计示例，实际工程须按现行规范取值）}
  \label{tab:basic}
  \begin{tabular}{lll}
    \toprule
    项目 & 符号 & 取值 \\
    \midrule
    跨度 & $L$ & \qty{18}{\metre} \\
    柱距 & $B$ & \qty{6}{\metre} \\
    檐口高度 & $H$ & \qty{6}{\metre} \\
    屋面恒荷载标准值 & $g_k$ & \qty{0.45}{\kilo\newton\per\square\metre} \\
    屋面活荷载标准值 & $q_k$ & \qty{0.30}{\kilo\newton\per\square\metre} \\
    钢材牌号 & -- & Q355B \\
    \bottomrule
  \end{tabular}
\end{table}

\section{结构方案与选型}
\begin{table}[htbp]
  \centering
  \caption{屋盖结构方案比较}
  \label{tab:schemes}
  \begin{tabularx}{\textwidth}{lXXX}
    \toprule
    方案 & 用钢量 & 施工便利性 & 适用性评价 \\
    \midrule
    实腹式钢梁 & 较高 & 工厂预制、现场高强螺栓连接 & 刚度好，适合中等跨度 \\
    桁架式屋架 & 较低 & 杆件多，节点与吊装工作量大 & 适合大跨度或荷载较大情形 \\
    网架结构 & 中等 & 安装精度要求高 & 适合大跨公共建筑，造价较高 \\
    \bottomrule
  \end{tabularx}
\end{table}
结合跨度、荷载、施工条件与全寿命成本，本文选用变截面实腹式门式刚架方案。

\section{设计计算}
\subsection{荷载组合}
按承载能力极限状态，基本组合设计值取
\begin{equation}
  S_d = \gamma_G S_{Gk} + \gamma_Q S_{Qk},\qquad
  \gamma_G = 1.30,\quad \gamma_Q = 1.50.
  \label{eq:combo}
\end{equation}
沿屋面每延米恒荷载与活荷载标准值分别为
\begin{align}
  g_k' &= g_k B = 0.45\times 6 = \qty{2.70}{\kilo\newton\per\metre}, \label{eq:gk}\\
  q_k' &= q_k B = 0.30\times 6 = \qty{1.80}{\kilo\newton\per\metre}. \label{eq:qk}
\end{align}
相应设计值为 $g_d = 1.30\times 2.70 = \qty{3.51}{\kilo\newton\per\metre}$，$q_d = 1.50\times 1.80 = \qty{2.70}{\kilo\newton\per\metre}$。

\subsection{内力估算}
按简支梁模型估算跨中弯矩标准值：
\begin{equation}
  M_k = \frac{(g_k'+q_k')L^2}{8}
  = \frac{(2.70+1.80)\times 18^2}{8}
  \approx \qty{182.3}{\kilo\newton\metre}.
  \label{eq:moment}
\end{equation}
设计弯矩为
\begin{equation}
  M_d = \frac{(g_d+q_d)L^2}{8}
  = \frac{(3.51+2.70)\times 18^2}{8}
  \approx \qty{251.5}{\kilo\newton\metre}.
\end{equation}

\subsection{截面验算}
初选焊接 H 型钢截面 $H\,500\times 250\times 8\times 12$，截面模量取 $W_x = \qty{1.36e6}{\cubic\milli\metre}$，抗弯强度验算：
\begin{equation}
  \sigma = \frac{M_d}{W_x}
  = \frac{251.5\times 10^6}{1.36\times 10^6}
  \approx \qty{184.9}{\mega\pascal}
  \le f = \qty{305}{\mega\pascal}.
  \label{eq:stress}
\end{equation}
抗弯强度满足要求。请继续补充整体稳定、局部稳定、挠度与节点连接验算，并写明所依据的规范条款。

\section{校核结果汇总}
\begin{table}[htbp]
  \centering
  \caption{主要验算结果（示例计算，须按实际截面与规范复核）}
  \label{tab:check}
  \begin{tabular}{lccc}
    \toprule
    验算项目 & 计算值 & 限值 & 结论 \\
    \midrule
    抗弯应力 & \qty{184.9}{\mega\pascal} & \qty{305}{\mega\pascal} & 满足 \\
    跨中挠度 & $L/420$ & $L/250$ & 满足 \\
    高厚比 & 待计算 & 规范限值 & 待复核 \\
    \bottomrule
  \end{tabular}
\end{table}

\begin{resultbox}[设计结论]
在给定示例荷载与截面条件下，主梁抗弯强度与变形验算满足要求；施工图阶段仍需完成稳定、连接与节点域复核，并由注册结构工程师审定。
\end{resultbox}

\section{设计总结与改进方向}
总结选型理由、主要计算结果与尚需深化的工作，如风荷载与地震作用组合、支座构造、防腐防火与全寿命碳排放比较。

\begin{thebibliography}{9}
\bibitem{gb50017} 中华人民共和国住房和城乡建设部. 钢结构设计标准: GB 50017--2017[S]. 北京: 中国建筑工业出版社, 2017.
\bibitem{gb51022} 中华人民共和国住房和城乡建设部. 门式刚架轻型房屋钢结构技术规范: GB 51022--2015[S]. 北京: 中国建筑工业出版社, 2015.
\bibitem{gb50009} 中华人民共和国住房和城乡建设部. 建筑结构荷载规范: GB 50009--2012[S]. 北京: 中国建筑工业出版社, 2012.
\end{thebibliography}

\end{document}
"""

ZH_TEMPLATES = {
    "mcm_zh": {
        "title": "数学建模竞赛论文",
        "badge": "MCM · XeLaTeX",
        "desc": "摘要页、问题重述、符号表、组合预测与优化模型、灵敏度分析",
        "engine": "xelatex",
        "files": {"main.tex": MCM_ZH},
    },
    "ee_report_zh": {
        "title": "电气电子实验报告",
        "badge": "EE · XeLaTeX",
        "desc": "一阶 RC 滤波器实验：传递函数、siunitx 数据表与误差分析",
        "engine": "xelatex",
        "files": {"main.tex": EE_REPORT_ZH},
    },
    "med_report_zh": {
        "title": "医学研究报告",
        "badge": "IMRaD · XeLaTeX",
        "desc": "结构化摘要、资料与方法、基线表、局限性、伦理与数据声明",
        "engine": "xelatex",
        "files": {"main.tex": MED_REPORT_ZH},
    },
    "law_paper_zh": {
        "title": "法学案例论文",
        "badge": "LAW · XeLaTeX",
        "desc": "案情时间线、争议焦点卡片、规范分析、类案比较与脚注引注",
        "engine": "xelatex",
        "files": {"main.tex": LAW_PAPER_ZH},
    },
    "econ_report_zh": {
        "title": "经济金融分析报告",
        "badge": "ECON · XeLaTeX",
        "desc": "面板固定效应模型、变量表、回归三线表、稳健性与风险提示",
        "engine": "xelatex",
        "files": {"main.tex": ECON_REPORT_ZH},
    },
    "se_doc_zh": {
        "title": "软件设计说明书",
        "badge": "SRS · XeLaTeX",
        "desc": "需求清单、分层架构、数据表、REST 接口与测试用例模板",
        "engine": "xelatex",
        "files": {"main.tex": SE_DOC_ZH},
    },
    "eng_design_zh": {
        "title": "工程设计计算书",
        "badge": "ENG · XeLaTeX",
        "desc": "门式刚架选型、荷载组合、内力与截面验算、校核汇总表",
        "engine": "xelatex",
        "files": {"main.tex": ENG_DESIGN_ZH},
    },
}