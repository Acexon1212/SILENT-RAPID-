//+------------------------------------------------------------------+
//| SILENT RAPID XAUUSD Demo Signal Monitor                            |
//| Read-only preparation EA. It cannot submit, modify, or close orders.|
//+------------------------------------------------------------------+
#property strict
#property version   "1.000"
#property description "Read-only XAUUSD monitor; conditional levels only; no order execution."

input string InpAllowedServer = "TradewillGlobal-Server";
input string InpSymbol = "XAUUSD";
input ENUM_TIMEFRAMES InpTimeframe = PERIOD_M15;
input int InpFastEMA = 20;
input int InpSlowEMA = 50;
input int InpRSIPeriod = 14;
input int InpATRPeriod = 14;
input double InpATRStopMultiple = 1.5;
input double InpTP1_R = 1.0;
input double InpTP2_R = 2.0;
input double InpMaxSpreadPrice = 0.80; // provisional research ceiling; calibrate on TradeWill.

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
   if(InpSymbol != "XAUUSD" || InpAllowedServer != "TradewillGlobal-Server")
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
      Print("SILENT RAPID: cannot select ", InpSymbol,
            ". Confirm the broker's exact Gold symbol name.");
      return INIT_FAILED;
   }
   if(InpFastEMA < 2 || InpSlowEMA <= InpFastEMA ||
      InpRSIPeriod < 2 || InpATRPeriod < 2 ||
      InpATRStopMultiple <= 0.0 || InpTP1_R <= 0.0 ||
      InpTP2_R <= InpTP1_R || InpMaxSpreadPrice <= 0.0)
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
   Print("SILENT RAPID XAUUSD monitor initialized. Order execution is not implemented.");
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

   const double spread_price = tick.ask - tick.bid;
   if(spread_price > InpMaxSpreadPrice)
   {
      g_status = StringFormat("WAIT — SPREAD %.3f EXCEEDS PROVISIONAL LIMIT %.3f",
                              spread_price, InpMaxSpreadPrice);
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
      const double risk = atr1 * InpATRStopMultiple;
      const double sl = entry - risk;
      const double tp1 = entry + risk * InpTP1_R;
      const double tp2 = entry + risk * InpTP2_R;
      g_status = StringFormat("CONDITIONAL BUY | E %s | SL %s | TP1 %s | TP2 %s | RSI %.1f",
                              DoubleToString(entry, digits), DoubleToString(sl, digits),
                              DoubleToString(tp1, digits), DoubleToString(tp2, digits), rsi1);
   }
   else if(sell_cross)
   {
      const double entry = tick.bid;
      const double risk = atr1 * InpATRStopMultiple;
      const double sl = entry + risk;
      const double tp1 = entry - risk * InpTP1_R;
      const double tp2 = entry - risk * InpTP2_R;
      g_status = StringFormat("CONDITIONAL SELL | E %s | SL %s | TP1 %s | TP2 %s | RSI %.1f",
                              DoubleToString(entry, digits), DoubleToString(sl, digits),
                              DoubleToString(tp1, digits), DoubleToString(tp2, digits), rsi1);
   }
   else
   {
      g_status = StringFormat("WAIT — NO CLOSED-BAR EMA CROSS | RSI %.1f", rsi1);
   }

   Comment("SILENT RAPID XAUUSD\n", g_status,
           "\nCONDITIONAL RESEARCH ONLY — READ ONLY / NO ORDERS");
   Print("SILENT RAPID: ", g_status);
}
//+------------------------------------------------------------------+
