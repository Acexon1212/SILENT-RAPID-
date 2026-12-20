//+------------------------------------------------------------------+
//|                              GoldenBulletFlip_ResearchLogger.mq5 |
//| Closed-candle signal logger only. NEVER sends or modifies orders. |
//+------------------------------------------------------------------+
#property strict
#property version   "1.00"
#property description "Research-only logger for a pre-session XAUUSD range breakout."

// The user's BtcDana server was previously described as GMT+2.
// Set this to the current broker-server -> WAT offset. Example: GMT+2 server = -1.
input int    ServerToWATOffsetHours = -1;
input int    RangeStartHourWAT     = 11;
input int    RangeEndHourWAT       = 12;
input int    TradeStartHourWAT     = 13;
input int    TradeEndHourWAT       = 17;
input double StopDistancePrice     = 2.00;
input double TargetDistancePrice   = 25.00;
input double MaxSpreadPoints       = 250.0;
input string OutputFileName        = "GoldenBulletFlip_research_signals.csv";

datetime g_lastM5Bar = 0;
int      g_loggedDay = -1;
bool     g_signalLoggedToday = false;

// Convert broker-server bar timestamps into WAT using the configured offset.
datetime ToWAT(const datetime server_time)
{
   return server_time + ServerToWATOffsetHours * 3600;
}

int WATDayKey(const datetime wat_time)
{
   MqlDateTime dt;
   TimeToStruct(wat_time, dt);
   return dt.year * 10000 + dt.mon * 100 + dt.day;
}

bool IsHourWindow(const datetime wat_time, const int start_hour, const int end_hour)
{
   MqlDateTime dt;
   TimeToStruct(wat_time, dt);
   return (dt.hour >= start_hour && dt.hour < end_hour);
}

bool AppendSignal(const string side,
                  const datetime signal_wat,
                  const double range_high,
                  const double range_low,
                  const double close_price,
                  const double spread_points,
                  const double proposed_entry,
                  const double proposed_sl,
                  const double proposed_tp)
{
   int handle = FileOpen(OutputFileName,
                         FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ,
                         ',');
   if(handle == INVALID_HANDLE)
   {
      Print("Could not open research CSV. Error=", GetLastError());
      return false;
   }

   if(FileSize(handle) == 0)
      FileWrite(handle, "time_wat", "symbol", "side", "range_high", "range_low",
                "signal_close", "spread_points", "reference_entry",
                "reference_sl", "reference_tp", "mode");

   FileSeek(handle, 0, SEEK_END);
   FileWrite(handle,
             TimeToString(signal_wat, TIME_DATE | TIME_MINUTES),
             _Symbol,
             side,
             DoubleToString(range_high, _Digits),
             DoubleToString(range_low, _Digits),
             DoubleToString(close_price, _Digits),
             DoubleToString(spread_points, 1),
             DoubleToString(proposed_entry, _Digits),
             DoubleToString(proposed_sl, _Digits),
             DoubleToString(proposed_tp, _Digits),
             "RESEARCH_ONLY_NO_ORDERS");
   FileClose(handle);
   return true;
}

bool GetTodayRange(const int today_key, double &range_high, double &range_low)
{
   range_high = -DBL_MAX;
   range_low  = DBL_MAX;

   MqlRates bars[];
   ArraySetAsSeries(bars, true);
   int copied = CopyRates(_Symbol, PERIOD_M5, 1, 600, bars);
   if(copied <= 0)
   {
      Print("Waiting for M5 history. CopyRates error=", GetLastError());
      return false;
   }

   int found = 0;
   for(int i = 0; i < copied; i++)
   {
      datetime bar_wat = ToWAT(bars[i].time);
      if(WATDayKey(bar_wat) != today_key)
         continue;

      if(IsHourWindow(bar_wat, RangeStartHourWAT, RangeEndHourWAT))
      {
         range_high = MathMax(range_high, bars[i].high);
         range_low  = MathMin(range_low, bars[i].low);
         found++;
      }
   }

   return (found > 0 && range_high > range_low && range_low < DBL_MAX);
}

int OnInit()
{
   if(RangeStartHourWAT < 0 || RangeStartHourWAT > 23 ||
      RangeEndHourWAT < 1 || RangeEndHourWAT > 24 ||
      RangeStartHourWAT >= RangeEndHourWAT ||
      TradeStartHourWAT < 0 || TradeStartHourWAT > 23 ||
      TradeEndHourWAT < 1 || TradeEndHourWAT > 24 ||
      TradeStartHourWAT >= TradeEndHourWAT ||
      StopDistancePrice <= 0.0 || TargetDistancePrice <= 0.0 ||
      MaxSpreadPoints <= 0.0)
   {
      Print("Invalid inputs. Check hours, stop/target distances and spread cap.");
      return INIT_PARAMETERS_INCORRECT;
   }

   Print("GoldenBulletFlip Research Logger initialized. ",
         "Research only: no order functions are used. ",
         "ServerToWATOffsetHours=", ServerToWATOffsetHours);
   return INIT_SUCCEEDED;
}

void OnTick()
{
   datetime current_bar = iTime(_Symbol, PERIOD_M5, 0);
   if(current_bar <= 0 || current_bar == g_lastM5Bar)
      return;
   g_lastM5Bar = current_bar;

   // Use only the last fully closed M5 candle (shift 1).
   MqlRates signal_bar[1];
   if(CopyRates(_Symbol, PERIOD_M5, 1, 1, signal_bar) != 1)
      return;

   datetime signal_open_wat  = ToWAT(signal_bar[0].time);
   datetime signal_close_wat = signal_open_wat + PeriodSeconds(PERIOD_M5);
   int today_key = WATDayKey(signal_close_wat);

   if(today_key != g_loggedDay)
   {
      g_loggedDay = today_key;
      g_signalLoggedToday = false;
   }

   if(g_signalLoggedToday)
      return;

   // The breakout is evaluated only after the range has completed and
   // during the agreed 13:00-17:00 WAT window.
   if(!IsHourWindow(signal_close_wat, TradeStartHourWAT, TradeEndHourWAT))
      return;

   double range_high, range_low;
   if(!GetTodayRange(today_key, range_high, range_low))
   {
      Print("No complete pre-session range found for WAT day ", today_key);
      return;
   }

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick) || tick.ask <= 0.0 || tick.bid <= 0.0)
      return;

   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(point <= 0.0)
      return;

   double spread_points = (tick.ask - tick.bid) / point;
   if(spread_points > MaxSpreadPoints)
   {
      Print("Candidate window blocked by spread: ", spread_points,
            " points; cap=", MaxSpreadPoints);
      return;
   }

   double closed_price = signal_bar[0].close;
   string side = "";
   double entry = 0.0, sl = 0.0, tp = 0.0;

   if(closed_price > range_high)
   {
      side  = "BUY";
      entry = tick.ask; // Reference quote only; no order is sent.
      sl    = entry - StopDistancePrice;
      tp    = entry + TargetDistancePrice;
   }
   else if(closed_price < range_low)
   {
      side  = "SELL";
      entry = tick.bid; // Reference quote only; no order is sent.
      sl    = entry + StopDistancePrice;
      tp    = entry - TargetDistancePrice;
   }
   else
      return;

   if(AppendSignal(side, signal_close_wat, range_high, range_low,
                   closed_price, spread_points, entry, sl, tp))
   {
      g_signalLoggedToday = true;
      Print("RESEARCH SIGNAL ", side,
            " | WAT=", TimeToString(signal_close_wat, TIME_DATE | TIME_MINUTES),
            " | range=", DoubleToString(range_low, _Digits), " - ",
            DoubleToString(range_high, _Digits),
            " | close=", DoubleToString(closed_price, _Digits),
            " | spread_pts=", DoubleToString(spread_points, 1),
            " | NO ORDER SENT");
   }
}
//+------------------------------------------------------------------+
