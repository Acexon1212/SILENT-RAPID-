//+------------------------------------------------------------------+
//| InspectXauUsdSpecification.mq5                                   |
//| Read-only broker specification and P/L diagnostic.               |
//| Does NOT place, modify, or close trades.                           |
//+------------------------------------------------------------------+
#property script_show_inputs

input double RulesPagePriceStep = 0.01;
input double TestVolume = 0.01;
input double StandardLotVolume = 1.00;

void PrintDoubleProperty(const string label, const ENUM_SYMBOL_INFO_DOUBLE property)
{
   double value = 0.0;
   ResetLastError();
   if(SymbolInfoDouble(_Symbol, property, value))
      PrintFormat("%s = %.10f", label, value);
   else
      PrintFormat("%s = READ_FAILED error=%d", label, GetLastError());
}

void PrintIntegerProperty(const string label, const ENUM_SYMBOL_INFO_INTEGER property)
{
   long value = 0;
   ResetLastError();
   if(SymbolInfoInteger(_Symbol, property, value))
      PrintFormat("%s = %I64d", label, value);
   else
      PrintFormat("%s = READ_FAILED error=%d", label, GetLastError());
}

void PrintHypotheticalProfit(const ENUM_ORDER_TYPE orderType,
                             const double volume,
                             const double openPrice,
                             const double closePrice,
                             const string label)
{
   double profit = 0.0;
   ResetLastError();
   if(OrderCalcProfit(orderType, _Symbol, volume, openPrice, closePrice, profit))
      PrintFormat("%s volume=%.2f open=%.5f close=%.5f estimated_account_currency_PnL=%.5f",
                  label, volume, openPrice, closePrice, profit);
   else
      PrintFormat("%s CALC_FAILED error=%d", label, GetLastError());
}

void OnStart()
{
   MqlTick quote;
   if(!SymbolInfoTick(_Symbol, quote) || quote.bid <= 0.0 || quote.ask < quote.bid)
   {
      PrintFormat("No valid Bid/Ask quote for %s. Error=%d", _Symbol, GetLastError());
      return;
   }

   Print("=== SILENT RAPID READ-ONLY SYMBOL DIAGNOSTIC ===");
   PrintFormat("Symbol=%s Bid=%.5f Ask=%.5f TimeMsc=%I64d",
               _Symbol, quote.bid, quote.ask, quote.time_msc);

   PrintIntegerProperty("Digits", SYMBOL_DIGITS);
   PrintDoubleProperty("Point", SYMBOL_POINT);
   PrintDoubleProperty("TickSize", SYMBOL_TRADE_TICK_SIZE);
   PrintDoubleProperty("TickValue", SYMBOL_TRADE_TICK_VALUE);
   PrintDoubleProperty("TickValueProfit", SYMBOL_TRADE_TICK_VALUE_PROFIT);
   PrintDoubleProperty("TickValueLoss", SYMBOL_TRADE_TICK_VALUE_LOSS);
   PrintDoubleProperty("ContractSize", SYMBOL_TRADE_CONTRACT_SIZE);
   PrintIntegerProperty("CalculationMode", SYMBOL_TRADE_CALC_MODE);
   PrintDoubleProperty("VolumeMin", SYMBOL_VOLUME_MIN);
   PrintDoubleProperty("VolumeMax", SYMBOL_VOLUME_MAX);
   PrintDoubleProperty("VolumeStep", SYMBOL_VOLUME_STEP);
   PrintIntegerProperty("StopsLevelPoints", SYMBOL_TRADE_STOPS_LEVEL);
   PrintIntegerProperty("FreezeLevelPoints", SYMBOL_TRADE_FREEZE_LEVEL);
   PrintIntegerProperty("TradeExecution", SYMBOL_TRADE_EXEMODE);
   PrintIntegerProperty("FillingModeFlags", SYMBOL_FILLING_MODE);
   PrintIntegerProperty("SwapMode", SYMBOL_SWAP_MODE);
   PrintDoubleProperty("SwapLong", SYMBOL_SWAP_LONG);
   PrintDoubleProperty("SwapShort", SYMBOL_SWAP_SHORT);

   if(RulesPagePriceStep <= 0.0 || TestVolume <= 0.0 || StandardLotVolume <= 0.0)
   {
      Print("Invalid input: price step and test volumes must be positive.");
      return;
   }

   // These are calculations only. No OrderSend/OrderSendAsync call exists.
   PrintHypotheticalProfit(ORDER_TYPE_BUY, StandardLotVolume,
                           quote.ask, quote.ask + RulesPagePriceStep,
                           "BUY_RULES_STEP_STANDARD_LOT");
   PrintHypotheticalProfit(ORDER_TYPE_SELL, StandardLotVolume,
                           quote.bid, quote.bid - RulesPagePriceStep,
                           "SELL_RULES_STEP_STANDARD_LOT");
   PrintHypotheticalProfit(ORDER_TYPE_BUY, TestVolume,
                           quote.ask, quote.ask + RulesPagePriceStep,
                           "BUY_RULES_STEP_MIN_VOLUME");
   PrintHypotheticalProfit(ORDER_TYPE_SELL, TestVolume,
                           quote.bid, quote.bid - RulesPagePriceStep,
                           "SELL_RULES_STEP_MIN_VOLUME");

   Print("=== END DIAGNOSTIC: NO ORDERS WERE SENT ===");
}
