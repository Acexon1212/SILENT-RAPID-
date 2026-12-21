//+------------------------------------------------------------------+
//| SILENT RAPID EURUSD Demo Signal Monitor                           |
//| Read-only preparation EA: deliberately contains no order calls.   |
//+------------------------------------------------------------------+
#property strict
#property version   "0.1.0"
#property description "Read-only EURUSD signal monitor; no trading or order execution."

input string InpAllowedServer = "TradewillGlobal-Server";
input string InpSymbol = "EURUSD";
input ENUM_TIMEFRAMES InpTimeframe = PERIOD_M15;
input int InpFastEMA = 20;
input int InpSlowEMA = 50;
input int InpRSIPeriod = 14;
input int InpATRPeriod = 14;
input double InpATRStopMultiple = 1.5;
input double InpRewardRisk = 2.0;
input double InpMaxSpreadPoints = 20.0;

int g_fast = INVALID_HANDLE;
int g_slow = INVALID_HANDLE;
int g_rsi = INVALID_HANDLE;
int g_atr = INVALID_HANDLE;
datetime g_last_bar = 0;
string g_status = "INITIALIZING";

bool ReadOne(const int handle, const int shift, double &value)
{
   double buffer[];
   ArraySetAsSeries(buffer, true);
   if(handle == INVALID_HANDLE || CopyBuffer(handle, 0, shift, 1, buffer) != 1)
      return false;
   value = buffer[0];
   return MathIsValidNumber(value);
}

bool IsAllowedDemo()
{
   const string server = AccountInfoString(ACCOUNT_SERVER);
   const long mode = AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(server != InpAllowedServer)
   {
      g_status = "BLOCKED: SERVER NOT ALLOW-LISTED";
      return false;
   }
   if(mode != ACCOUNT_TRADE_MODE_DEMO)
   {
      g_status = "BLOCKED: ACCOUNT IS NOT DEMO";
      return false;
   }
   return true;
}

int OnInit()
{
   if(InpSymbol != "EURUSD" || InpAllowedServer != "TradewillGlobal-Server")
   {
      Print("SILENT RAPID: immutable broker/instrument allow-list mismatch.");
      return INIT_FAILED;
   }
   if(!IsAllowedDemo())
   {
      Print("SILENT RAPID: ", g_status);
      return INIT_FAILED;
   }
   if(!SymbolSelect(InpSymbol, true))
   {
      Print("SILENT RAPID: cannot select ", InpSymbol);
      return INIT_FAILED;
   }
   if(InpFastEMA < 2 || InpSlowEMA <= InpFastEMA ||
      InpRSIPeriod < 2 || InpATRPeriod < 2 ||
      InpATRStopMultiple <= 0.0 || InpRewardRisk <= 0.0)
      return INIT_PARAMETERS_INCORRECT;

   g_fast = iMA(InpSymbol, InpTimeframe, InpFastEMA, 0, MODE_EMA, PRICE_CLOSE);
   g_slow = iMA(InpSymbol, InpTimeframe, InpSlowEMA, 0, MODE_EMA, PRICE_CLOSE);
   g_rsi  = iRSI(InpSymbol, InpTimeframe, InpRSIPeriod, PRICE_CLOSE);
   g_atr  = iATR(InpSymbol, InpTimeframe, InpATRPeriod);
   if(g_fast == INVALID_HANDLE || g_slow == INVALID_HANDLE ||
      g_rsi == INVALID_HANDLE || g_atr == INVALID_HANDLE)
   {
      Print("SILENT RAPID: indicator initialization failed.");
      return INIT_FAILED;
   }
   g_status = "READY — READ ONLY / NO ORDERS";
   Print("SILENT RAPID EURUSD monitor initialized. Order execution is not implemented.");
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(g_fast != INVALID_HANDLE) IndicatorRelease(g_fast);
   if(g_slow != INVALID_HANDLE) IndicatorRelease(g_slow);
   if(g_rsi  != INVALID_HANDLE) IndicatorRelease(g_rsi);
   if(g_atr  != INVALID_HANDLE) IndicatorRelease(g_atr);
   Comment("");
}

void OnTick()
{
   if(!IsAllowedDemo())
   {
      Comment(g_status);
      return;
   }

   datetime bar_time = iTime(InpSymbol, InpTimeframe, 0);
   if(bar_time <= 0 || bar_time == g_last_bar)
      return;
   g_last_bar = bar_time;

   MqlTick tick;
   if(!SymbolInfoTick(InpSymbol, tick) || tick.ask <= tick.bid || tick.bid <= 0.0)
   {
      g_status = "WAIT — INVALID OR MISSING QUOTE";
      Comment(g_status);
      return;
   }

   const double point = SymbolInfoDouble(InpSymbol, SYMBOL_POINT);
   if(point <= 0.0)
   {
      g_status = "WAIT — INVALID SYMBOL POINT";
      Comment(g_status);
      return;
   }
   const double spread_points = (tick.ask - tick.bid) / point;
   if(spread_points > InpMaxSpreadPoints)
   {
      g_status = StringFormat("WAIT — SPREAD %.1f POINTS EXCEEDS LIMIT", spread_points);
      Comment(g_status);
      return;
   }

   double fast1, fast2, slow1, slow2, rsi1, atr1;
   if(!ReadOne(g_fast, 1, fast1) || !ReadOne(g_fast, 2, fast2) ||
      !ReadOne(g_slow, 1, slow1) || !ReadOne(g_slow, 2, slow2) ||
      !ReadOne(g_rsi, 1, rsi1) || !ReadOne(g_atr, 1, atr1) || atr1 <= 0.0)
   {
      g_status = "WAIT — INDICATOR DATA NOT READY";
      Comment(g_status);
      return;
   }

   const bool buy_cross = (fast2 <= slow2 && fast1 > slow1 && rsi1 > 50.0);
   const bool sell_cross = (fast2 >= slow2 && fast1 < slow1 && rsi1 < 50.0);
   const int digits = (int)SymbolInfoInteger(InpSymbol, SYMBOL_DIGITS);

   if(buy_cross)
   {
      const double entry = tick.ask;
      const double sl = entry - atr1 * InpATRStopMultiple;
      const double tp = entry + (entry - sl) * InpRewardRisk;
      g_status = StringFormat("CONDITIONAL BUY | entry %s | SL %s | TP %s | RSI %.1f | spread %.1f pts",
                              DoubleToString(entry, digits), DoubleToString(sl, digits),
                              DoubleToString(tp, digits), rsi1, spread_points);
   }
   else if(sell_cross)
   {
      const double entry = tick.bid;
      const double sl = entry + atr1 * InpATRStopMultiple;
      const double tp = entry - (sl - entry) * InpRewardRisk;
      g_status = StringFormat("CONDITIONAL SELL | entry %s | SL %s | TP %s | RSI %.1f | spread %.1f pts",
                              DoubleToString(entry, digits), DoubleToString(sl, digits),
                              DoubleToString(tp, digits), rsi1, spread_points);
   }
   else
   {
      g_status = StringFormat("WAIT — NO CLOSED-BAR EMA CROSS | RSI %.1f | spread %.1f pts",
                              rsi1, spread_points);
   }

   Comment("SILENT RAPID EURUSD\n", g_status,
           "\nREAD ONLY — NO ORDERS CAN BE SENT");
   Print("SILENT RAPID: ", g_status);
}
//+------------------------------------------------------------------+
