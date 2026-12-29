# %% Setup
import json, matplotlib.pyplot as plt, seaborn as sns, pandas as pd
import store
FIG = store.ROOT / "static/figures"; FIG.mkdir(parents=True, exist_ok=True)
o, i = store.orders, store.items; p = store.products(i); found = []
sns.set_theme(style="darkgrid")
def save(name, finding):
    plt.title(name); plt.tight_layout(); plt.savefig(FIG / f"{len(found)+1:02}.png", dpi=90); plt.show(); plt.close()
    found.append({"title": name, "finding": finding, "img": f"/static/figures/{len(found)+1:02}.png"}); print(finding)
def bars(s, name, text):
    plt.figure(figsize=(9, 4.5)); sns.barplot(x=s.values, y=s.index.astype(str), color="#e6a100"); save(name, text)
# %% 1-3 Trends (the last month is partial)
m = o.groupby("Month").agg(revenue=("revenue", "sum"), orders=("Invoice", "count")); m["aov"] = m.revenue / m.orders
for col, name in [("revenue", "Monthly revenue"), ("orders", "Monthly orders"), ("aov", "Average order value")]:
    plt.figure(figsize=(9, 4)); sns.lineplot(x=m.index, y=m[col], marker="o"); plt.xticks(rotation=90)
    save(name, f"{name} peaks in {m[col].idxmax()} at {m[col].max():,.0f}.")
# %% 4-6 Products and countries
for col, name in [("revenue", "Top products by revenue"), ("units", "Top products by units")]:
    s = p.groupby("Description")[col].sum().nlargest(10); bars(s, name, f"{s.index[0]} leads with {s.iloc[0]:,.0f} {col}.")
c = o.groupby("Country").revenue.sum().sort_values(ascending=False)
bars(c.head(10), "Revenue by country", f"{c.index[0]} gives {c.iloc[0]/c.sum():.1%} of revenue.")
# %% 7-8 Timing
for col, name in [("Weekday", "Revenue by weekday"), ("Hour", "Revenue by hour")]:
    s = o.groupby(col).revenue.sum(); bars(s, name, f"The strongest {col.lower()} is {s.idxmax()}.")
# %% 9 Distribution
plt.figure(figsize=(9, 4)); sns.histplot(o.revenue[o.revenue < o.revenue.quantile(.99)], bins=50)
save("Order value distribution", f"Skewed: mean {o.revenue.mean():,.0f}, median {o.revenue.median():,.0f}.")
# %% 10 Correlation
corr = p[["revenue", "units", "orders"]].corr(); plt.figure(figsize=(6, 4)); sns.heatmap(corr, annot=True)
save("Product correlation", f"Revenue and units correlation is {corr.iloc[0,1]:.2f} (not causation).")
# %% 11 Concentration
cum = p.revenue.sort_values(ascending=False).cumsum().values / p.revenue.sum()
plt.figure(figsize=(9, 4)); plt.plot(cum); plt.axhline(.8, ls="--", color="red")
save("Pareto curve", f"{(cum < .8).sum()+1:,} of {len(cum):,} product rows give 80% of revenue.")
# %% 12 Repeat customers
n = o.dropna(subset=["Customer"]).groupby("Customer").size()
s = pd.cut(n, [0, 1, 2, 5, 10, 10**9], labels=["1", "2", "3-5", "6-10", "11+"]).value_counts(sort=False)
bars(s, "Orders per customer", f"{(n > 1).mean():.1%} of identified customers ordered more than once.")
# %% 13-15 Box plot, scatter plot, pair plot
top = o[o.Country.isin(c.head(5).index) & (o.revenue < o.revenue.quantile(.95))]
plt.figure(figsize=(9, 4)); sns.boxplot(data=top, x="Country", y="revenue")
save("Order value by country (box plot)", "The line in each box is the median order value (top 5 countries, largest 5% hidden).")
plt.figure(figsize=(9, 4)); sns.scatterplot(data=p, x="units", y="revenue", s=10); plt.xscale("log"); plt.yscale("log")
save("Units vs revenue (scatter, log scale)", "Products selling more units generally earn more, with wide spread because prices differ.")
g = sns.pairplot(p[["revenue", "units", "orders"]].sample(min(800, len(p)), random_state=0), corner=True, plot_kws={"s": 8})
save("Pair plot of product measures", "Each panel compares two product measures; the diagonal shows one distribution.")
# %% 16 Seasonality of the biggest products
top8 = p.groupby("StockCode").revenue.sum().nlargest(8).index
full = i[i.StockCode.isin(top8) & i.Month.between("2010-01", "2010-12")]
names = i.groupby("StockCode").Description.first()
h = full.pivot_table(index="StockCode", columns=full.Month.str[5:], values="revenue", aggfunc="sum").fillna(0)
h = h.div(h.sum(axis=1), axis=0); h.index = [names[c][:28] for c in h.index]
plt.figure(figsize=(10, 4.5)); sns.heatmap(h, cmap="YlOrBr")
peaks = int(h.idxmax(axis=1).isin(["09", "10", "11", "12"]).sum())
save("Seasonality of top products (2010)", f"{peaks} of the {len(h)} biggest products had their best 2010 month between September and December.")
(FIG / "findings.json").write_text(json.dumps(found))
