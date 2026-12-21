import sys

from pathlib import Path
import platform
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # 画面に表示せず、画像の保存だけを行う
import matplotlib.pyplot as plt

# ---- 日本語フォントの設定（OSごとに切り替え） ----
if platform.system() == "Darwin":      # Mac
    plt.rcParams["font.family"] = "Hiragino Sans"
elif platform.system() == "Windows":   # Windows
    plt.rcParams["font.family"] = ["Meiryo", "Yu Gothic"]

# ---- デザインの設定（モダンな配色とスタイル） ----
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # 青・オレンジ・エメラルド・山吹
TEXT_MAIN = "#191919"   # タイトルなど、濃い文字
TEXT_SUB = "#666666"    # 軸や凡例など、控えめな文字
GRID = "#e7e7e7"        # 目盛り線

# 部署ごとの色を固定する（どのグラフでも同じ部署は同じ色にする）
DEPT_COLORS = {"営業": COLORS[0], "開発": COLORS[1], "管理": COLORS[2], "人事": COLORS[3]}

plt.rcParams.update({
    "axes.spines.top": False,      # 上の枠線を消す
    "axes.spines.right": False,    # 右の枠線を消す
    "axes.edgecolor": "#c2c2c2",
    "axes.labelcolor": TEXT_SUB,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.titlecolor": TEXT_MAIN,
    "axes.titlepad": 14,
    "xtick.color": TEXT_SUB,
    "ytick.color": TEXT_SUB,
    "axes.grid": True,
    "axes.grid.axis": "y",         # 横方向の目盛り線だけ
    "grid.color": GRID,
    "axes.axisbelow": True,        # 目盛り線をグラフの後ろに
    "legend.frameon": False,       # 凡例の枠を消す
    "legend.labelcolor": TEXT_SUB,
})

# このファイルがあるフォルダを基準にする
BASE_DIR = Path(__file__).parent
CSV_PATH = BASE_DIR / "scores.csv"
REQUIRED_COLUMNS = ["名前", "所属", "スコア"]


def error_exit(message):
    """エラー内容を日本語で表示して、プログラムを終了する"""
    print(f"【エラー】{message}")
    sys.exit(1)


# ① ファイルがあるか
if not CSV_PATH.exists():
    error_exit(f"CSVファイルが見つかりません: {CSV_PATH}")

# ② 文字コードがUTF-8か
try:
    df = pd.read_csv(CSV_PATH, encoding="utf-8")
except UnicodeDecodeError:
    error_exit("CSVの文字コードがUTF-8ではありません。UTF-8で保存し直してください。")

# ③ 必要な列がそろっているか
missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
if missing:
    error_exit(f"CSVに必要な列がありません: {', '.join(missing)}")

# ④ データが空でないか
if df.empty:
    error_exit("CSVにデータが1行もありません。")

# ⑤ スコアが0〜100の数値か
df["スコア"] = pd.to_numeric(df["スコア"], errors="coerce")
bad_rows = df[df["スコア"].isna() | (df["スコア"] < 0) | (df["スコア"] > 100)]
if not bad_rows.empty:
    error_exit("スコアが0〜100の数値になっていない行があります:\n"
               + bad_rows.to_string())

# 中身を確認する
print("--- 先頭5行 ---")
print(df.head())

print("\n--- 行数と列数 ---")
print(df.shape)

print("\n--- 所属ごとの人数 ---")
print(df["所属"].value_counts())

# ---- 円グラフ：所属ごとの参加者数と割合 ----
counts = df["所属"].value_counts()
total = counts.sum()

fig, ax = plt.subplots(figsize=(6, 6))
wedges, labels, pcts = ax.pie(
    counts,
    labels=counts.index,
    colors=[DEPT_COLORS.get(d, "#9c9c9c") for d in counts.index],
    autopct=lambda p: f"{p:.1f}%\n({round(p * total / 100)}人)",
    startangle=90,
    counterclock=False,
    wedgeprops={"edgecolor": "white", "linewidth": 2},  # 扇形の間に白いすき間
    textprops={"color": TEXT_MAIN, "fontsize": 12},
)
for dept, text in zip(counts.index, pcts):
    text.set_fontweight("bold")
    # 山吹色（人事）の上は白だと読みにくいので黒、それ以外は白
    text.set_color(TEXT_MAIN if dept == "人事" else "white")

ax.set_title("所属ごとの参加者数と割合")
fig.savefig(BASE_DIR / "pie_chart.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("\n円グラフを保存しました: pie_chart.png")

# ---- 棒グラフ：所属ごとの平均点・最高点・最低点 ----
stats = df.groupby("所属")["スコア"].agg(["mean", "max", "min"])
stats = stats.sort_values("mean", ascending=False)
stats.columns = ["平均点", "最高点", "最低点"]
overall_mean = df["スコア"].mean()

print("\n--- 所属ごとの集計 ---")
print(stats.round(1))

fig, ax = plt.subplots(figsize=(9, 5))
stats.plot.bar(ax=ax, rot=0, color=COLORS[:3], width=0.75,
               edgecolor="white", linewidth=2)

for container in ax.containers:
    ax.bar_label(container, fmt="%.1f", fontsize=9, color="white",
                 fontweight="bold", padding=-14)  # 棒の内側に数値を表示

ax.axhline(overall_mean, color=TEXT_SUB, linestyle="--", linewidth=1.2,
           zorder=0.9,  # 棒の後ろに描く
           label=f"全体平均（{overall_mean:.1f}点）")

ax.xaxis.grid(False)
ax.set_title("所属ごとのスコア（平均・最高・最低）")
ax.set_xlabel("所属")
ax.set_ylabel("スコア（点）")
ax.set_ylim(0, 105)
ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))

fig.savefig(BASE_DIR / "bar_chart.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("\n棒グラフを保存しました: bar_chart.png")

# ---- ヒストグラム：全参加者のスコア分布 ----
bins = range(70, 101, 5)  # 70, 75, 80, ... 100 の区切り（5点刻み・6区間）

fig, ax = plt.subplots(figsize=(8, 5))
n, edges, patches = ax.hist(df["スコア"], bins=bins, color=COLORS[0],
                            edgecolor="white", linewidth=2, label="人数")
ax.bar_label(patches, fmt="%d人", color=TEXT_SUB, padding=3)

ax.axvline(overall_mean, color=TEXT_SUB, linestyle="--", linewidth=1.2,
           label=f"全体平均（{overall_mean:.1f}点）")

ax.xaxis.grid(False)
ax.set_xticks(list(bins))
ax.set_title("全参加者のスコア分布")
ax.set_xlabel("スコア（点）")
ax.set_ylabel("人数（人）")
ax.set_ylim(0, n.max() + 2)
ax.legend(loc="upper left")

fig.savefig(BASE_DIR / "histogram.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("\nヒストグラムを保存しました: histogram.png")