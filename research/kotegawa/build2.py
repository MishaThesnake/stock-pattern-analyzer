from build1 import *
_, w = load(BUILD_END); p = Panel(w); c3 = lambda: dict(week=4, day=2)
go(p, [dict(entry='bb', rank='rel30', cap=c3()), dict(entry='bb', rank='rel30', regime=50, cap=c3()), dict(entry='bb', rank='rel30', regime=100, cap=c3()),
       dict(entry='bb', rank='rel30', regime=100, exit='ma10', cap=c3()), dict(entry='bb', rank='rel30', regime=100, exit='never', maxb=10, cap=c3()),
       dict(entry='don20', rank='rel30', regime=50, cap=c3()), dict(entry='bbsq', rank='rel30', cap=c3()),
       dict(entry='bb', regime=50, short='don20', sexit='ma10', sregime=50, cap=c3()), dict(entry='bb', regime=50, short='don20', sexit='ma20', sregime=50, cap=c3()),
       dict(entry='bb', regime=50, short='bb', sexit='ma20', sregime=50, cap=c3()), dict(entry='bb', regime=100, short='don20', sexit='ma10', sregime=100, cap=c3()),
       dict(entry='bb', regime=100, short='don20', sexit='ma20', sregime=100, cap=c3()), dict(entry='bb', regime=100, short='bb', sexit='ma20', sregime=100, cap=c3())])
