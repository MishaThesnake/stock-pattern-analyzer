//+------------------------------------------------------------------+
//| Falcon Peak: draws the daily scan on the chart.                  |
//| DRAWS ONLY. It contains no trading functions and no web requests.|
//| Reads MQL5\Files\falcon\levels.tsv, written by scan.py.          |
//+------------------------------------------------------------------+
#property copyright "Falcon Peak"
#property version   "1.00"
#property description "Shows the Falcon Peak scan: entry, stop and which rules passed. Draws only, never trades."
#property indicator_chart_window
#property indicator_buffers 2
#property indicator_plots   2
#property indicator_label1  "50-day average"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_width1  1
#property indicator_label2  "200-day average"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrOrange
#property indicator_width2  2

input string InpSymbol   = "";   // Scan symbol, if your broker's name differs (empty = this chart)
input int    InpFontSize = 9;    // Text size
input int    InpMaxAge   = 5;    // Warn when the scan data is older than this many days

const string PREFIX = "FalconPeak_";
const string FILE   = "falcon\\levels.tsv";
double ma50[], ma200[];
int    h50 = INVALID_HANDLE, h200 = INVALID_HANDLE;

int OnInit()
  {
   SetIndexBuffer(0, ma50, INDICATOR_DATA);
   SetIndexBuffer(1, ma200, INDICATOR_DATA);
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, EMPTY_VALUE);
   PlotIndexSetDouble(1, PLOT_EMPTY_VALUE, EMPTY_VALUE);
   PlotIndexSetInteger(0, PLOT_DRAW_BEGIN, 50);
   PlotIndexSetInteger(1, PLOT_DRAW_BEGIN, 200);
   if(_Period == PERIOD_D1)
     {
      h50  = iMA(_Symbol, PERIOD_D1, 50, 0, MODE_SMA, PRICE_CLOSE);
      h200 = iMA(_Symbol, PERIOD_D1, 200, 0, MODE_SMA, PRICE_CLOSE);
      if(h50 == INVALID_HANDLE || h200 == INVALID_HANDLE)
         return(INIT_FAILED);
     }
   EventSetTimer(60);
   Draw();
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   ObjectsDeleteAll(0, PREFIX);
   if(h50 != INVALID_HANDLE)  IndicatorRelease(h50);
   if(h200 != INVALID_HANDLE) IndicatorRelease(h200);
   ChartRedraw();
  }

void OnTimer() { Draw(); }

int OnCalculate(const int rates_total, const int prev_calculated, const datetime &time[], const double &open[],
                const double &high[], const double &low[], const double &close[], const long &tick_volume[],
                const long &volume[], const int &spread[])
  {
   if(_Period != PERIOD_D1)      // daily averages are only meaningful on a daily chart
     {
      ArrayInitialize(ma50, EMPTY_VALUE);
      ArrayInitialize(ma200, EMPTY_VALUE);
      return(rates_total);
     }
   if(BarsCalculated(h50) < rates_total || BarsCalculated(h200) < rates_total)
      return(0);
   int n = (prev_calculated <= 0 || prev_calculated > rates_total) ? rates_total : rates_total - prev_calculated + 1;
   if(CopyBuffer(h50, 0, 0, n, ma50) <= 0 || CopyBuffer(h200, 0, 0, n, ma200) <= 0)
      return(0);
   return(rates_total);
  }

// True when the broker's symbol is the scan symbol, alone or with a suffix such as ".x"
bool SameSymbol(const string chart, const string scan)
  {
   if(chart == scan) return(true);
   int n = StringLen(scan);
   if(StringLen(chart) <= n || StringSubstr(chart, 0, n) != scan) return(false);
   ushort c = StringGetCharacter(chart, n);
   return(c == '.' || c == '_' || c == '#');
  }

void Line(const string id, const double price, const color clr, const string text)
  {
   string name = PREFIX + id;
   ObjectCreate(0, name, OBJ_HLINE, 0, 0, price);
   ObjectSetInteger(0, name, OBJPROP_COLOR, clr);
   ObjectSetInteger(0, name, OBJPROP_WIDTH, 2);
   ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
   ObjectSetString(0, name, OBJPROP_TEXT, text);
   ObjectSetString(0, name, OBJPROP_TOOLTIP, text + " " + DoubleToString(price, _Digits));
  }

void Text(const int row, const string text, const color clr)
  {
   string name = PREFIX + "t" + IntegerToString(row);
   ObjectCreate(0, name, OBJ_LABEL, 0, 0, 0);
   ObjectSetInteger(0, name, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetInteger(0, name, OBJPROP_XDISTANCE, 14);
   ObjectSetInteger(0, name, OBJPROP_YDISTANCE, 32 + row*(InpFontSize*2));
   ObjectSetInteger(0, name, OBJPROP_FONTSIZE, InpFontSize);
   ObjectSetString(0, name, OBJPROP_FONT, "Consolas");
   ObjectSetInteger(0, name, OBJPROP_COLOR, clr);
   ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
   ObjectSetString(0, name, OBJPROP_TEXT, text);
  }

void Panel(const int rows)
  {
   string name = PREFIX + "bg";
   ObjectCreate(0, name, OBJ_RECTANGLE_LABEL, 0, 0, 0);
   ObjectSetInteger(0, name, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetInteger(0, name, OBJPROP_XDISTANCE, 6);
   ObjectSetInteger(0, name, OBJPROP_YDISTANCE, 24);
   ObjectSetInteger(0, name, OBJPROP_XSIZE, InpFontSize*48);
   ObjectSetInteger(0, name, OBJPROP_YSIZE, 16 + rows*(InpFontSize*2));
   ObjectSetInteger(0, name, OBJPROP_BGCOLOR, C'24,28,36');
   ObjectSetInteger(0, name, OBJPROP_BORDER_TYPE, BORDER_FLAT);
   ObjectSetInteger(0, name, OBJPROP_COLOR, clrDimGray);
   ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
  }

void Draw()
  {
   string want = (InpSymbol == "") ? _Symbol : InpSymbol, f[];
   bool found = false;
   int h = FileOpen(FILE, FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE, 0, CP_UTF8);
   ObjectsDeleteAll(0, PREFIX);
   if(h == INVALID_HANDLE)
     {
      Panel(2);
      Text(0, "FALCON PEAK", clrWhite);
      Text(1, "Scan file not found (error " + IntegerToString(GetLastError()) + ")", clrTomato);
      ChartRedraw();
      return;
     }
   while(!FileIsEnding(h) && !found)
     {
      string row = FileReadString(h);
      if(StringSplit(row, '\t', f) == 6 && SameSymbol(want, f[0])) found = true;
     }
   FileClose(h);
   if(!found)
     {
      Panel(2);
      Text(0, "FALCON PEAK  " + want, clrWhite);
      Text(1, "Not in the daily scan", clrSilver);
      ChartRedraw();
      return;
     }
   string day = f[1];
   StringReplace(day, "-", ".");
   bool old = (TimeLocal() - StringToTime(day)) > (long)InpMaxAge*86400;
   double entry = StringToDouble(f[3]), stop = StringToDouble(f[4]);
   string t[];
   int n = StringSplit(f[5], '|', t);
   Panel(n + 3);
   Text(0, "FALCON PEAK  " + f[0] + "  data " + f[1], clrWhite);
   if(old) Text(1, "OLD SCAN: do not use these levels", clrTomato);
   else    Text(1, f[2] == "SIGNAL" ? "SIGNAL (you decide and place it)" : f[2] == "PAPER" ? "PAPER TRADE" : "NO SIGNAL",
                f[2] == "SIGNAL" ? clrLime : f[2] == "PAPER" ? clrGold : clrSilver);
   for(int i = 0; i < n; i++)
      Text(i + 2, t[i], StringFind(t[i], "[yes]") == 0 ? clrLightGreen : StringFind(t[i], "[NO]") == 0 ? clrSalmon : clrWhite);
   Text(n + 2, "Levels use data-feed prices, not FTMO quotes", clrSilver);
   if(entry > 0 && stop > 0 && !old)
     {
      Line("entry", entry, clrDodgerBlue, "Falcon entry");
      Line("stop", stop, clrRed, "Falcon stop");
     }
   ChartRedraw();
  }
