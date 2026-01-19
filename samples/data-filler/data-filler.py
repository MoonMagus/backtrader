#!/usr/bin/env python
# -*- coding: utf-8; py-indent-offset:4 -*-
###############################################################################
#
# 版权所有 (C) 2015-2023 Daniel Rodriguez
#
# 本程序为自由软件：您可以根据自由软件基金会发布的 GNU 通用公共许可证的条款
# 重新分发和/或修改它，可以选择使用许可证的第3版，或者（由您选择）任何更高版本。
#
# 本程序的发布是希望它能够有用，但不提供任何担保；甚至没有针对特定用途的
# 适销性或适用性的暗示担保。有关更多详细信息，请参阅 GNU 通用公共许可证。
#
# 您应该已经收到了随本程序一起提供的 GNU 通用公共许可证副本。
# 如果没有，请参阅 <http://www.gnu.org/licenses/>。
#
###############################################################################
"""
数据过滤器/填充器示例

本示例演示如何使用 SessionFilter 和 SessionFiller 过滤器来
过滤交易时段外的数据和填充缺失的 K 线。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import datetime
import math

# 以上导入可以移至独立模块
import backtrader as bt
import backtrader.feeds as btfeeds
import backtrader.utils.flushfile
import backtrader.filters as btfilters

from relativevolume import RelativeVolume


def runstrategy():
    args = parse_args()

    # 创建 cerebro 引擎
    cerebro = bt.Cerebro()

    # 从参数获取日期
    fromdate = datetime.datetime.strptime(args.fromdate, '%Y-%m-%d')
    todate = datetime.datetime.strptime(args.todate, '%Y-%m-%d')

    # 获取交易时段时间以传递给指标
    # datetime.time 没有 strptime 方法...
    dtstart = datetime.datetime.strptime(args.tstart, '%H:%M')
    dtend = datetime.datetime.strptime(args.tend, '%H:%M')

    # 创建数据源
    data = btfeeds.BacktraderCSVData(
        dataname=args.data,
        fromdate=fromdate,
        todate=todate,
        timeframe=bt.TimeFrame.Minutes,
        compression=1,
        sessionstart=dtstart,  # 内部只使用 "time" 部分
        sessionend=dtend,  # 内部只使用 "time" 部分
    )

    if args.filter:
        data.addfilter(btfilters.SessionFilter)

    if args.filler:
        data.addfilter(btfilters.SessionFiller, fill_vol=args.fvol)

    # 将数据添加到 cerebro
    cerebro.adddata(data)

    if args.relvol:
        # 计算回溯周期 - tend tstart 在同一天
        # + 1 以包含区间 dstart <-> dtend 的最后时刻
        td = ((dtend - dtstart).seconds // 60) + 1
        cerebro.addindicator(RelativeVolume,
                             period=td,
                             volisnan=math.isnan(args.fvol))

    # 添加空策略
    cerebro.addstrategy(bt.Strategy)

    # 添加 CSV 写入器
    if args.writer:
        cerebro.addwriter(bt.WriterFile, csv=args.wrcsv)

    # 运行回测 - 无交易 - 禁用标准统计
    cerebro.run(stdstats=False)

    # 如果请求则绘图
    if args.plot:
        cerebro.plot(numfigs=args.numfigs, volume=True)


def parse_args():
    parser = argparse.ArgumentParser(
        description='数据过滤器/填充器示例')

    parser.add_argument('--data', '-d',
                        default='../../datas/2006-01-02-volume-min-001.txt',
                        help='添加到系统的数据文件')

    parser.add_argument('--filter', '-ft', action='store_true',
                        help='使用交易时段开始/结束时间过滤')

    parser.add_argument('--filler', '-fl', action='store_true',
                        help='填充开始/结束时间内缺失的 K 线')

    parser.add_argument('--fvol', required=False, default=0.0,
                        type=float,
                        help='用于填充缺失 K 线成交量的值（默认：0.0）')

    parser.add_argument('--tstart', '-ts',
                        default='09:15',
                        help='交易时段过滤器的开始时间（HH:MM）')

    parser.add_argument('--tend', '-te',
                        default='17:15',
                        help='交易时段过滤器的结束时间（HH:MM）')

    parser.add_argument('--relvol', '-rv', action='store_true',
                        help='添加相对成交量指标')

    parser.add_argument('--fromdate', '-f',
                        default='2006-01-01',
                        help='开始日期，格式：YYYY-MM-DD')

    parser.add_argument('--todate', '-t',
                        default='2006-12-31',
                        help='结束日期，格式：YYYY-MM-DD')

    parser.add_argument('--writer', '-w', action='store_true',
                        help='添加写入器到 cerebro')

    parser.add_argument('--wrcsv', '-wc', action='store_true',
                        help='在写入器中启用 CSV 输出')

    parser.add_argument('--plot', '-p', action='store_true',
                        help='绘制数据图表')

    parser.add_argument('--numfigs', '-n', default=1,
                        help='使用的图表数量')

    return parser.parse_args()


if __name__ == '__main__':
    runstrategy()
