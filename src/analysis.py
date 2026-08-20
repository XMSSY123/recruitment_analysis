import pandas as pd
from pyecharts.charts import Bar, Pie, Line, HeatMap
from pyecharts import options as opts
import re

# 读数据，洗好的csv
df = pd.read_csv('data/jobs_cleaned.csv')
# 薪资清洗，写法统一成月薪千元
def clean_salary(salary_str):
    # 空的或者写薪资面议的，直接跳过，后面画图会自动过滤
    if pd.isna(salary_str) or '面议' in str(salary_str):
        return None

    # 去掉逗号，比如 1,000 ，转数字报错
    text = str(salary_str).strip().replace(',', '')

    # 抠出数字，6-8千抠出6和8, 1.5万/月抠出1.5
    match = re.search(r'([\d.]+)-?([\d.]+)?', text)
    if not match:
        return None

    low = float(match.group(1))
    # 范围取中间值比如6-8千取7千
    high = float(match.group(2)) if match.group(2) else low
    mid = (low + high) / 2

    # 换算成千/月
    if '千/月' in text:
        return mid                 # 本来就是千/月
    elif '万/月' in text:
        return mid * 10            # 万/月乘10
    elif '万/年' in text:
        return (mid * 10) / 12     # 万/年先转千/年再除12
    elif '千/年' in text:
        return mid / 12            # 千/年直接除12
    elif '元/月' in text or '元/天' in text:
        return mid / 1000          # 元/月除1000
    else:
        return mid                 # 没写单位默认千/月

# 生成新列，后面薪资分析全用这一列
df['月薪(千元)'] = df['薪资'].apply(clean_salary)

#  []['']统一换成未标注，饼图会出现空标签
df['公司性质'] = df['公司性质'].apply(lambda x: '未标注' if str(x).strip() in ['[]', "['']", '', 'nan'] else x)
df['公司规模'] = df['公司规模'].apply(lambda x: '未标注' if str(x).strip() in ['[]', "['']", '', 'nan'] else x)

# 第一部分，基础统计，看看数据先
# 1.城市分布top15，水平柱状图
# 城市名有长有短，竖着放标签会挤成一坨
city_top15 = df['城市'].value_counts().head(15)    # 统计每个城市的岗位数，取前15
bar_city = Bar()                                    # 创建柱状图
bar_city.add_xaxis(city_top15.index.tolist())       # x城市名
bar_city.add_yaxis('岗位数量', city_top15.values.tolist())  # y岗位数
bar_city.reversal_axis()                            # 翻成水平，城市名就在左边竖着排了
bar_city.set_global_opts(                           # 设置全局配置
    title_opts=opts.TitleOpts(title='岗位城市分布 Top15'),  # 标题
    yaxis_opts=opts.AxisOpts(name='城市'),           # y轴标签（翻转后是左边的标签）
    xaxis_opts=opts.AxisOpts(name='岗位数量')         # x轴标签（翻转后是底下的标签）
)
bar_city.render('static/figures/01_city_bar.html')  # 保存成html
print("图表1：城市分布 Top15 已生成")

# 2.行业分布top15，跟城市一样的逻辑，换个字段名
industry_top15 = df['行业'].value_counts().head(15)   # 统计每个行业的岗位数
bar_industry = Bar()                                   # 创建柱状图
bar_industry.add_xaxis(industry_top15.index.tolist())
bar_industry.add_yaxis('岗位数量', industry_top15.values.tolist())
bar_industry.reversal_axis()                           # 翻成水平
bar_industry.set_global_opts(
    title_opts=opts.TitleOpts(title='岗位行业分布 Top15'),
    yaxis_opts=opts.AxisOpts(name='行业'),
    xaxis_opts=opts.AxisOpts(name='岗位数量')
)
bar_industry.render('static/figures/02_industry_bar.html')
print("图表2：行业分布 Top15 已生成")

# 3.学历分布，用环形饼图，中间挖个洞比实心好看点
education_counts = df['学历要求'].value_counts()      # 统计学历数量
data_pair = list(zip(education_counts.index.tolist(), education_counts.values.tolist()))  # 转成[('本科',12000),..]格式
pie_education = Pie()                                 # 创建饼图
pie_education.add(
    series_name='学历要求',                           # 系列名称，鼠标悬停显示
    data_pair=data_pair,                              # 数据
    radius=['40%', '70%']                             # 40%到70%环形，中间挖个洞
)
pie_education.set_global_opts(
    title_opts=opts.TitleOpts(title='学历要求分布'),
    legend_opts=opts.LegendOpts(orient='vertical', pos_right='10%', pos_top='center')  # 图例放右边居中
)
pie_education.set_series_opts(
    label_opts=opts.LabelOpts(formatter='{b}: {c} ({d}%)')  # 标签 显示名称:数量(百分比)
)
pie_education.render('static/figures/03_education_pie.html')
print("图表3：学历要求分布已生成")

# 4.公司性质分布，和学历一样的饼图逻辑
company_type_counts = df['公司性质'].value_counts()
data_pair = list(zip(company_type_counts.index.tolist(), company_type_counts.values.tolist()))
pie_company_type = Pie()                              # 创建饼图
pie_company_type.add(
    series_name='公司性质',
    data_pair=data_pair,
    radius=['40%', '70%']
)
pie_company_type.set_global_opts(
    title_opts=opts.TitleOpts(title='公司性质分布'),
    legend_opts=opts.LegendOpts(orient='vertical', pos_right='10%', pos_top='center')
)
pie_company_type.set_series_opts(
    label_opts=opts.LabelOpts(formatter='{b}: {c} ({d}%)')
)
pie_company_type.render('static/figures/04_company_type_pie.html')
print("图表4：公司性质分布已生成")

# 5.经验要求分布，柱状图，经验名比较短不用翻转
experience_counts = df['经验要求'].value_counts()      # 统计每种经验要求数量
bar_experience = Bar()                                 # 创建柱状图
bar_experience.add_xaxis(experience_counts.index.tolist())
bar_experience.add_yaxis('岗位数量', experience_counts.values.tolist())
bar_experience.set_global_opts(
    title_opts=opts.TitleOpts(title='经验要求分布'),
    yaxis_opts=opts.AxisOpts(name='岗位数量'),
    xaxis_opts=opts.AxisOpts(name='经验要求')
)
bar_experience.render('static/figures/05_experience_bar.html')
print("图表5：经验要求分布已生成")

# 第二部分，交叉分析，看什么因素影响薪资
# 6.城市和薪资的关系，取岗位最多的10个城市算平均
top10_cities = df['城市'].value_counts().head(10).index.tolist()  # 取岗位数前10的城市名
city_avg_salary = df[df['城市'].isin(top10_cities)].groupby('城市')['月薪(千元)'].mean().sort_values(ascending=False)  # 分组算均值，降序

bar_city_salary = Bar()                               # 创建柱状图
bar_city_salary.add_xaxis(city_avg_salary.index.tolist())
bar_city_salary.add_yaxis('平均月薪(千元)', city_avg_salary.values.round(2).tolist())  # round保留两位小数
bar_city_salary.set_global_opts(
    title_opts=opts.TitleOpts(title='各城市平均薪资对比（Top10）'),
    yaxis_opts=opts.AxisOpts(name='平均月薪(千元)'),
    xaxis_opts=opts.AxisOpts(name='城市', axislabel_opts=opts.LabelOpts(rotate=45))  # x轴标签转45度防重叠
)
bar_city_salary.render('static/figures/06_city_salary_bar.html')
print("图表6：城市×平均薪资对比已生成")

# 7.学历和薪资，学历越高薪资越高是常识，数据验证一下
edu_avg_salary = df.groupby('学历要求')['月薪(千元)'].mean().sort_values(ascending=False)  # 按学历分组算平均薪资

bar_edu_salary = Bar()                                # 创建柱状图
bar_edu_salary.add_xaxis(edu_avg_salary.index.tolist())
bar_edu_salary.add_yaxis('平均月薪(千元)', edu_avg_salary.values.round(2).tolist())
bar_edu_salary.set_global_opts(
    title_opts=opts.TitleOpts(title='不同学历平均薪资对比'),
    yaxis_opts=opts.AxisOpts(name='平均月薪(千元)'),
    xaxis_opts=opts.AxisOpts(name='学历要求', axislabel_opts=opts.LabelOpts(rotate=45))
)
bar_edu_salary.render('static/figures/07_edu_salary_bar.html')
print("图表7：学历×平均薪资对比已生成")

# 8.经验和薪资，用折线图
# 不能按字母排，按年限从小到大手动指定，不然折线图会乱
exp_order = ['无需经验', '应届生', '1年以下', '1-3年', '3-5年', '5-7年', '8-9年', '5年以上']
exp_df = df[df['经验要求'].isin(exp_order)]            # 过滤出有这些值的行
exp_avg_salary = exp_df.groupby('经验要求')['月薪(千元)'].mean().reindex(exp_order).dropna()  # 算均值，按指定顺序重排

line_exp_salary = Line()                              # 创建折线图
line_exp_salary.add_xaxis(exp_avg_salary.index.tolist())
line_exp_salary.add_yaxis('平均月薪(千元)', exp_avg_salary.values.round(2).tolist(),
                          is_smooth=True,                           # 平滑曲线
                          label_opts=opts.LabelOpts(is_show=True))  # 每个点上标数字
line_exp_salary.set_global_opts(
    title_opts=opts.TitleOpts(title='不同经验要求平均薪资趋势'),
    yaxis_opts=opts.AxisOpts(name='平均月薪(千元)'),
    xaxis_opts=opts.AxisOpts(name='经验要求', axislabel_opts=opts.LabelOpts(rotate=45))
) # 依旧标签
line_exp_salary.render('static/figures/08_exp_salary_line.html')
print("图表8：经验×平均薪资趋势已生成")

# 9.公司规模和薪资，大公司通常给得多，看看数据是不是这样，逻辑同上
scale_avg_salary = df.groupby('公司规模')['月薪(千元)'].mean().sort_values(ascending=False)

bar_scale_salary = Bar()                              # 创建柱状图
bar_scale_salary.add_xaxis(scale_avg_salary.index.tolist())
bar_scale_salary.add_yaxis('平均月薪(千元)', scale_avg_salary.values.round(2).tolist())
bar_scale_salary.set_global_opts(
    title_opts=opts.TitleOpts(title='不同公司规模平均薪资对比'),
    yaxis_opts=opts.AxisOpts(name='平均月薪(千元)'),
    xaxis_opts=opts.AxisOpts(name='公司规模', axislabel_opts=opts.LabelOpts(rotate=45))
)
bar_scale_salary.render('static/figures/09_scale_salary_bar.html')
print("图表9：公司规模×平均薪资对比已生成")

# 第三部分，深度分析，技能需求和城市行业集聚
# 10.各岗位核心技能需求，拆成4张图，放一起会有很多0
# 公司岗位介绍太多，技能也多，每个岗位只看前5个技能，尝试做词云失败了，无效词太多了
job_categories = {
    '数据分析': ['Python', 'SQL', 'Tableau', 'Excel', '机器学习', '数据挖掘', '统计分析', 'Hive', 'Spark'],
    '运营': ['活动策划', '用户增长', '社群运营', '内容运营', '转化率', '私域', 'DAU', 'KOL'],
    '开发': ['Java', 'Spring', 'Linux', 'Git', '微服务', 'Docker', 'Kubernetes', 'MySQL', 'Redis'],
    '销售': ['客户开发', '商务谈判', '招投标', '合同管理', '回款', '客户关系', 'CRM', 'KA']
}

chart_index = 0                                       # 计数器，给每张图编号，4张

for category, skills in job_categories.items():       # 遍历每种岗位
    # 筛选岗位名包含该类别的，比如数据分析师、数据分析主管都算数据分析
    category_df = df[df['岗位名称'].str.contains(category, na=False)]
    total = len(category_df)                          # 该岗位总共有多少条数据

    # 算覆盖率，比如Python在30条数据分析岗位里出现了15次，覆盖率50%
    coverage_list = []
    for skill in skills:
        pattern = re.compile(re.escape(skill), re.IGNORECASE)  # 忽略大小写
        count = category_df['岗位描述'].apply(                 # 统计包含该技能的岗位数
            lambda x: bool(pattern.search(str(x))) if pd.notna(x) else False
        ).sum()
        coverage = round(count / total * 100, 1) if total > 0 else 0  # 转成百分比
        coverage_list.append((skill, coverage))            # 加入列表

    # 只取前5，按覆盖率降序
    top5 = sorted(coverage_list, key=lambda x: x[1], reverse=True)[:5]
    skill_names = [s for s, _ in top5]                 # 技能名列表
    skill_values = [v for _, v in top5]                # 覆盖率列表

    bar = Bar()                                        # 创建柱状图
    bar.add_xaxis(skill_names)
    bar.add_yaxis('岗位需求占比 (%)', skill_values)
    bar.reversal_axis()                                # 翻成水平
    bar.set_global_opts(
        title_opts=opts.TitleOpts(title=f'{category}岗位核心技能需求（前5）'),
        xaxis_opts=opts.AxisOpts(name='岗位需求占比 (%)', max_=100),  # x轴最大100%
        yaxis_opts=opts.AxisOpts(name='技能')
    )

    chart_index += 1
    filename = f'static/figures/10_{chart_index}_{category}_skills.html'
    bar.render(filename)
    print(f"图表10-{chart_index}：{category}技能需求已生成")

# 11.城市和行业热力图，看哪些城市在哪些行业最密集
top10_cities = df['城市'].value_counts().head(10).index.tolist()
top10_industries = df['行业'].value_counts().head(10).index.tolist()

filtered_df = df[df['城市'].isin(top10_cities) & df['行业'].isin(top10_industries)]  # 只保留top10城市和行业的数据
cross_tab = pd.crosstab(filtered_df['城市'], filtered_df['行业'])  # 构建交叉表，行=城市，列=行业

# 转成三元组格式，热力图要这样传：[(行业, 城市, 数量), ...]
heatmap_data = []
for city in cross_tab.index:
    for industry in cross_tab.columns:
        count = cross_tab.loc[city, industry]
        if count > 0:                                  # 只保留有数据的格子
            heatmap_data.append((industry, city, int(count)))

heatmap = HeatMap()                                   # 创建热力图
heatmap.add_xaxis(top10_industries)                    # x轴是行业
heatmap.add_yaxis('岗位数量', top10_cities, heatmap_data,  # y轴是城市，数据是三元组
                   label_opts=opts.LabelOpts(is_show=True, position='inside'))  # 格子里显示数字
heatmap.set_global_opts(
    title_opts=opts.TitleOpts(title='城市×行业岗位分布热力图'),
    xaxis_opts=opts.AxisOpts(name='行业', axislabel_opts=opts.LabelOpts(rotate=45)),
    yaxis_opts=opts.AxisOpts(name='城市'),
    visualmap_opts=opts.VisualMapOpts(min_=0, max_=int(cross_tab.values.max()))  # 颜色映射范围
)
heatmap.render('static/figures/11_city_industry_heatmap.html')
print("图表11：城市×行业热力图已生成")

print("\n全部14张图表已生成到 static/figures/")