//+------------------------------------------------------------------+
//|                                     BtcDanaContractDiagnostic.mq5 |
//| Read-only symbol and risk diagnostic. Sends NO trade requests.   |
//+------------------------------------------------------------------+
#property strict
#property script_show_inputs
#property version "1.00"
#property description "Checks MT5 contract metadata and OrderCalcProfit for XAUUSD."

input double DiagnosticVolume       = 0.01;
input double StopDistancePrice      = 2.00;
input double ReportedOpeningFeeLot  = 15.00;
input double DailyStartingEquity    = 10.00;
input double MaxRiskFraction        = 0.01;

void OnStart()
{
   if(DiagnosticVolume <= 0.0 || StopDistancePrice <= 0.0 ||
      ReportedOpeningFeeLot < 0.0 || DailyStartingEquity <= 0.0 ||
      MaxRiskFraction <= 0.0 || MaxRiskFraction >= 1.0)
   {
      Print("Invalid diagnostic inputs.");
      return;
   }

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick) || tick.ask <= 0.0 || tick.bid <= 0.0)
   {
      Print("No valid quote for ", _Symbol, ". Error=", GetLastError());
      return;
   }

   double point       = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   double tick_size   = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tick_value  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tick_profit = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_PROFIT);
   double tick_loss   = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   double contract    = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   double vol_min     = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vol_step    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vol_max     = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   long digits        = SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   long spread_pts    = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);

   Print("=== READ-ONLY CONTRACT DIAGNOSTIC ===");
   Print("Symbol=", _Symbol,
         " | Digits=", digits,
         " | Point=", DoubleToString(point, 10),
         " | TickSize=", DoubleToString(tick_size, 10));
   Print("TickValue=", DoubleToString(tick_value, 8),
         " | TickValueProfit=", DoubleToString(tick_profit, 8),
         " | TickValueLoss=", DoubleToString(tick_loss, 8),
         " | ContractSize=", DoubleToString(contract, 4));
   Print("Volume min/step/max=", DoubleToString(vol_min, 4), "/",
         DoubleToString(vol_step, 4), "/", DoubleToString(vol_max, 4),
         " | SpreadPoints=", spread_pts);
   Print("Bid=", DoubleToString(tick.bid, (int)digits),
         " | Ask=", DoubleToString(tick.ask, (int)digits));

   double buy_profit = 0.0;
   double sell_profit = 0.0;
   bool buy_ok = OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, DiagnosticVolume,
                                 tick.ask, tick.ask - StopDistancePrice, buy_profit);
   bool sell_ok = OrderCalcProfit(ORDER_TYPE_SELL, _Symbol, DiagnosticVolume,
                                  tick.bid, tick.bid + StopDistancePrice, sell_profit);

   if(!buy_ok)
      Print("OrderCalcProfit BUY failed. Error=", GetLastError());
   else
      Print("BUY stop P/L (account currency) at ", DoubleToString(DiagnosticVolume, 4),
            " lots and ", DoubleToString(StopDistancePrice, 2),
            " price distance: ", DoubleToString(buy_profit, 2));

   if(!sell_ok)
      Print("OrderCalcProfit SELL failed. Error=", GetLastError());
   else
      Print("SELL stop P/L (account currency) at ", DoubleToString(DiagnosticVolume, 4),
            " lots and ", DoubleToString(StopDistancePrice, 2),
            " price distance: ", DoubleToString(sell_profit, 2));

   double opening_fee = DiagnosticVolume * ReportedOpeningFeeLot;
   double risk_budget = DailyStartingEquity * MaxRiskFraction;
   if(buy_ok)
      Print("BUY estimated loss incl reported opening fee (excl exit fee, slippage, swap)=",
            DoubleToString(MathAbs(MathMin(0.0, buy_profit)) + opening_fee, 2));
   if(sell_ok)
      Print("SELL estimated loss incl reported opening fee (excl exit fee, slippage, swap)=",
            DoubleToString(MathAbs(MathMin(0.0, sell_profit)) + opening_fee, 2));

   Print("Opening fee assumption=", DoubleToString(ReportedOpeningFeeLot, 2),
         " per lot; estimated opening fee at requested volume=", DoubleToString(opening_fee, 2));
   Print("Daily risk budget=", DoubleToString(risk_budget, 2),
         " (", DoubleToString(MaxRiskFraction * 100.0, 2),
         "% of ", DoubleToString(DailyStartingEquity, 2), ").");

   double margin = 0.0;
   if(OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, DiagnosticVolume, tick.ask, margin))
      Print("Estimated BUY margin required (account currency)=", DoubleToString(margin, 2));
   else
      Print("OrderCalcMargin failed. Error=", GetLastError());

   Print("Compare this output with the broker's contract sheet. ",
         "OrderCalcProfit is the MT5 terminal's estimate; it does not include commission, ",
         "slippage or future spread changes. No positions or orders were opened.");
   Print("=== END READ-ONLY DIAGNOSTIC ===");
}
//+------------------------------------------------------------------+
