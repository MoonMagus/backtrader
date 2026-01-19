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
Visual Chart 6 集成测试示例

本示例演示如何使用 backtrader 与 Visual Chart 6 进行集成，
包括实时数据获取、数据重采样/回放、以及交易执行等功能。
"""
from __future__ import (absolute_import, division, print_function,
                        unicode_literals)

import argparse
import datetime

# 以上导入可以移至独立模块
import backtrader as bt
from backtrader.utils import flushfile  # Win32 快速标准输出刷新
from backtrader.utils.py3 import string_types


class TestStrategy(bt.Strategy):
    params = dict(
        smaperiod=5,
        trade=False,
        stake=10,
        exectype=bt.Order.Market,
        stopafter=0,
        valid=None,
        cancel=0,
        donotsell=False,
        price=None,
        pstoplimit=None,
    )

    def __init__(self):
        # 控制交易操作入场
        self.orderid = list()
        self.order = None

        self.counttostop = 0
        self.datastatus = 0

        # 在数据上创建简单移动平均线
        self.sma = bt.indicators.MovAv.SMA(self.data, period=self.p.smaperiod)

        print('--------------------------------------------------')
        print('策略已创建')
        print('--------------------------------------------------')

    def notify_data(self, data, status, *args, **kwargs):
        print('*' * 5, 'DATA NOTIF:', data._getstatusname(status), *args)
        if status == data.LIVE:
            self.counttostop = self.p.stopafter
            self.datastatus = 1

    def notify_store(self, msg, *args, **kwargs):
        print('*' * 5, 'STORE NOTIF:', msg)

    def notify_order(self, order):
        if order.status in [order.Completed, order.Cancelled, order.Rejected]:
            self.order = None

        print('-' * 50, 'ORDER BEGIN', datetime.datetime.now())
        print(order)
        print('-' * 50, 'ORDER END')

    def notify_trade(self, trade):
        print('-' * 50, 'TRADE BEGIN', datetime.datetime.now())
        print(trade)
        print('-' * 50, 'TRADE END')

    def prenext(self):
        self.next(frompre=True)

    def next(self, frompre=False):
        txt = list()
        txt.append('%04d' % len(self))
        dtfmt = '%Y-%m-%dT%H:%M:%S.%f'
        txt.append('%s' % self.data.datetime.datetime(0).strftime(dtfmt))
        txt.append('{}'.format(self.data.open[0]))
        txt.append('{}'.format(self.data.high[0]))
        txt.append('{}'.format(self.data.low[0]))
        txt.append('{}'.format(self.data.close[0]))
        txt.append('{}'.format(self.data.volume[0]))
        txt.append('{}'.format(self.data.openinterest[0]))
        txt.append('{}'.format(self.sma[0]))
        print(', '.join(txt))

        if len(self.datas) > 1:
            txt = list()
            txt.append('%04d' % len(self))
            dtfmt = '%Y-%m-%dT%H:%M:%S.%f'
            txt.append('%s' % self.data1.datetime.datetime(0).strftime(dtfmt))
            txt.append('{}'.format(self.data1.open[0]))
            txt.append('{}'.format(self.data1.high[0]))
            txt.append('{}'.format(self.data1.low[0]))
            txt.append('{}'.format(self.data1.close[0]))
            txt.append('{}'.format(self.data1.volume[0]))
            txt.append('{}'.format(self.data1.openinterest[0]))
            txt.append('{}'.format(float('NaN')))
            print(', '.join(txt))

        if self.counttostop:  # stop after x live lines
            self.counttostop -= 1
            if not self.counttostop:
                self.env.runstop()
                return

        if not self.p.trade:
            return

        # if True and len(self.orderid) < 1:
        if self.datastatus and not self.position and len(self.orderid) < 1:
            self.order = self.buy(size=self.p.stake,
                                  exectype=self.p.exectype,
                                  price=self.p.price,
                                  plimit=self.p.pstoplimit,
                                  valid=self.p.valid)

            self.orderid.append(self.order)
        elif self.position.size > 0 and not self.p.donotsell:
            if self.order is None:
                size = self.p.stake // 2
                if not size:
                    size = self.position.size  # use the remaining
                self.order = self.sell(size=size, exectype=bt.Order.Market)

        elif self.order is not None and self.p.cancel:
            if self.datastatus > self.p.cancel:
                self.cancel(self.order)

        if self.datastatus:
            self.datastatus += 1

    def start(self):
        header = ['日期时间', '开盘价', '最高价', '最低价', '收盘价', '成交量',
                  '持仓量', 'SMA']
        print(', '.join(header))

        self.done = False


def runstrategy():
    args = parse_args()

    # 创建 cerebro 引擎
    cerebro = bt.Cerebro()

    storekwargs = dict()

    if not args.nostore:
        vcstore = bt.stores.VCStore(**storekwargs)

    if args.broker:
        brokerargs = dict(account=args.account, **storekwargs)
        if not args.nostore:
            broker = vcstore.getbroker(**brokerargs)
        else:
            broker = bt.brokers.VCBroker(**brokerargs)

        cerebro.setbroker(broker)

    timeframe = bt.TimeFrame.TFrame(args.timeframe)
    if args.resample or args.replay:
        datatf = bt.TimeFrame.Ticks
        datacomp = 1
    else:
        datatf = timeframe
        datacomp = args.compression

    fromdate = None
    if args.fromdate:
        dtformat = '%Y-%m-%d' + ('T%H:%M:%S' * ('T' in args.fromdate))
        fromdate = datetime.datetime.strptime(args.fromdate, dtformat)

    todate = None
    if args.todate:
        dtformat = '%Y-%m-%d' + ('T%H:%M:%S' * ('T' in args.todate))
        todate = datetime.datetime.strptime(args.todate, dtformat)

    VCDataFactory = vcstore.getdata if not args.nostore else bt.feeds.VCData

    datakwargs = dict(
        timeframe=datatf, compression=datacomp,
        fromdate=fromdate, todate=todate,
        historical=args.historical,
        qcheck=args.qcheck,
        tz=args.timezone
    )

    if args.nostore and not args.broker:   # neither store nor broker
        datakwargs.update(storekwargs)  # pass the store args over the data

    data0 = VCDataFactory(dataname=args.data0, tradename=args.tradename,
                          **datakwargs)

    data1 = None
    if args.data1 is not None:
        data1 = VCDataFactory(dataname=args.data1, **datakwargs)

    rekwargs = dict(
        timeframe=timeframe, compression=args.compression,
        bar2edge=not args.no_bar2edge,
        adjbartime=not args.no_adjbartime,
        rightedge=not args.no_rightedge,
    )

    if args.replay:
        cerebro.replaydata(data0, **rekwargs)

        if data1 is not None:
            cerebro.replaydata(data1, **rekwargs)

    elif args.resample:
        cerebro.resampledata(data0, **rekwargs)

        if data1 is not None:
            cerebro.resampledata(data1, **rekwargs)

    else:
        cerebro.adddata(data0)
        if data1 is not None:
            cerebro.adddata(data1)

    if args.valid is None:
        valid = None
    else:
        try:
            valid = float(args.valid)
        except:
            dtformat = '%Y-%m-%d' + ('T%H:%M:%S' * ('T' in args.valid))
            valid = datetime.datetime.strptime(args.valid, dtformat)
        else:
            valid = datetime.timedelta(seconds=args.valid)

    # 添加策略
    cerebro.addstrategy(TestStrategy,
                        smaperiod=args.smaperiod,
                        trade=args.trade,
                        exectype=bt.Order.ExecType(args.exectype),
                        stake=args.stake,
                        stopafter=args.stopafter,
                        valid=valid,
                        cancel=args.cancel,
                        donotsell=args.donotsell,
                        price=args.price,
                        pstoplimit=args.pstoplimit)

    # 实时数据...通过切换到 "exactbars" 模式避免长时间数据累积
    cerebro.run(exactbars=args.exactbars)

    if args.plot and args.exactbars < 1:  # 如果可能则绘图
        cerebro.plot()


def parse_args():
    parser = argparse.ArgumentParser(
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description='Visual Chart 6 集成测试')

    parser.add_argument('--exactbars', default=1, type=int,
                        required=False, action='store',
                        help='exactbars 级别，使用 0/-1/-2 启用绘图')

    parser.add_argument('--plot',
                        required=False, action='store_true',
                        help='如果可能则绘图')

    parser.add_argument('--stopafter', default=0, type=int,
                        required=False, action='store',
                        help='在 x 行实时数据后停止')

    parser.add_argument('--nostore',
                        required=False, action='store_true',
                        help='不使用 store 模式')

    parser.add_argument('--qcheck', default=0.5, type=float,
                        required=False, action='store',
                        help='定期通知/重采样/回放检查的超时时间')

    parser.add_argument('--no-timeoffset',
                        required=False, action='store_true',
                        help='不使用 TWS/系统时间偏移来处理无时间戳价格和对齐重采样')

    parser.add_argument('--data0', default=None,
                        required=True, action='store',
                        help='输入系统的数据 0')

    parser.add_argument('--tradename', default=None,
                        required=False, action='store',
                        help='资产的实际交易名称')

    parser.add_argument('--data1', default=None,
                        required=False, action='store',
                        help='输入系统的数据 1')

    parser.add_argument('--timezone', default=None,
                        required=False, action='store',
                        help='时间输出的时区（pytz 名称）')

    parser.add_argument('--historical',
                        required=False, action='store_true',
                        help='仅下载历史数据')

    parser.add_argument('--fromdate',
                        required=False, action='store',
                        help='历史数据下载的开始日期，格式：YYYY-MM-DD[THH:MM:SS]')

    parser.add_argument('--todate',
                        required=False, action='store',
                        help='历史数据下载的结束日期，格式：YYYY-MM-DD[THH:MM:SS]')

    parser.add_argument('--smaperiod', default=5, type=int,
                        required=False, action='store',
                        help='简单移动平均线的周期')

    pgroup = parser.add_mutually_exclusive_group(required=False)

    pgroup.add_argument('--replay',
                        required=False, action='store_true',
                        help='回放到选定的时间周期')

    pgroup.add_argument('--resample',
                        required=False, action='store_true',
                        help='重采样到选定的时间周期')

    parser.add_argument('--timeframe', default=bt.TimeFrame.Names[0],
                        choices=bt.TimeFrame.Names,
                        required=False, action='store',
                        help='重采样/回放的时间周期')

    parser.add_argument('--compression', default=1, type=int,
                        required=False, action='store',
                        help='重采样/回放的压缩比')

    parser.add_argument('--no-bar2edge',
                        required=False, action='store_true',
                        help='重采样/回放不使用 bar2edge')

    parser.add_argument('--no-adjbartime',
                        required=False, action='store_true',
                        help='重采样/回放不使用 adjbartime')

    parser.add_argument('--no-rightedge',
                        required=False, action='store_true',
                        help='重采样/回放不使用 rightedge')

    parser.add_argument('--broker',
                        required=False, action='store_true',
                        help='使用 VisualChart 作为经纪商')

    parser.add_argument('--account', default=None,
                        required=False, action='store',
                        help='选择经纪商账户（否则使用第一个）')

    parser.add_argument('--trade',
                        required=False, action='store_true',
                        help='执行示例买卖操作')

    parser.add_argument('--donotsell',
                        required=False, action='store_true',
                        help='买入后不卖出')

    parser.add_argument('--exectype', default=bt.Order.ExecTypes[0],
                        choices=bt.Order.ExecTypes,
                        required=False, action='store',
                        help='开仓时使用的执行类型')

    parser.add_argument('--price', default=None, type=float,
                        required=False, action='store',
                        help='限价单价格或止损触发价格')

    parser.add_argument('--pstoplimit', default=None, type=float,
                        required=False, action='store',
                        help='止损限价单的限价')

    parser.add_argument('--stake', default=10, type=int,
                        required=False, action='store',
                        help='买入操作的交易数量')

    parser.add_argument('--valid', default=None,
                        required=False, action='store',
                        help='有效期（秒数或 YYYY-MM-DD）')

    parser.add_argument('--cancel', default=0, type=int,
                        required=False, action='store',
                        help='在操作 n 根 K 线后取消买单，与限价单等订单类型配合使用')

    return parser.parse_args()


if __name__ == '__main__':
    runstrategy()
