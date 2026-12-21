//+------------------------------------------------------------------+
//| InspectXauUsdSpecification.mq5                                   |
//| Read-only broker specification and risk diagnostic.               |
//| Does NOT place, modify, or close trades.                           |
//+------------------------------------------------------------------+
#property strict
#property script_show_inputs
#property version "1.10"
#property description "TradeWill DEMO-only read-only XAUUSD contract and risk diagnostic."

input double TestStopDistancePrice = 2.00;
input double AdverseSlippagePerSidePrice = 0.02;
input double OpeningFeePerLotAccountCurrency = 15.00;
input double RoundTripCommissionPerLotAccountCurrency = 0.00;
input double StartingEquityAccountCurrency = 10.00;
input double MaxRiskFraction = 0.01;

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

bool CalcStopLoss(const ENUM_ORDER_TYPE orderType,
                  const double volume,
                  const double openPrice,
                  const double stopPrice,
                  double &lossAccountCurrency)
{
   double profit = 0.0;
   ResetLastError();
   if(!OrderCalcProfit(orderType, _Symbol, volume, openPrice, stopPrice, profit))
   {
      PrintFormat("OrderCalcProfit failed: order=%d volume=%.4f error=%d",
                  orderType, volume, GetLastError());
      return false;
   }
   lossAccountCurrency = MathMax(0.0, -profit);
   return true;
}

void PrintRiskCase(const string label,
                   const ENUM_ORDER_TYPE orderType,
                   const double volume,
                   const double openPrice,
                   const double stopPrice,
                   const double openingFeePerLot,
                   const double roundTripCommissionPerLot,
                   const double slippagePerSide,
                   const double riskBudget)
{
   double grossLoss = 0.0;
   if(!CalcStopLoss(orderType, volume, openPrice, stopPrice, grossLoss))
      return;

   // StopPrice already includes one adverse exit-slippage allowance.
   // Entry-side slippage is also reserved as an additional conservative
   // price-distance allowance using OrderCalcProfit at the same volume.
   double adjustedOpen = openPrice;
   double adjustedStop = stopPrice;
   if(orderType == ORDER_TYPE_BUY)
   {
      adjustedOpen += slippagePerSide;
      adjustedStop -= slippagePerSide;
   }
   else
   {
      adjustedOpen -= slippagePerSide;
      adjustedStop += slippagePerSide;
   }

   double totalPriceLoss = 0.0;
   if(!CalcStopLoss(orderType, volume, adjustedOpen, adjustedStop, totalPriceLoss))
      return;

   double fees = (openingFeePerLot + roundTripCommissionPerLot) * volume;
   double estimatedRisk = totalPriceLoss + fees;
   PrintFormat("%s volume=%.4f open=%.5f gross_price_loss=%.5f adjusted_stop=%.5f adjusted_price_loss=%.5f fees=%.5f TOTAL_ESTIMATED_RISK=%.5f risk_budget=%.5f result=%s",
               label, volume, openPrice, grossLoss, adjustedStop, totalPriceLoss, fees,
               estimatedRisk, riskBudget,
               estimatedRisk <= riskBudget ? "WITHIN_BUDGET" : "REJECT");
}

void OnStart()
{
   const string expectedServer = "TradewillGlobal-Server";
   const string actualServer = AccountInfoString(ACCOUNT_SERVER);
   const long accountMode = AccountInfoInteger(ACCOUNT_TRADE_MODE);
   const string accountCurrency = AccountInfoString(ACCOUNT_CURRENCY);

   if(actualServer != expectedServer)
   {
      PrintFormat("BLOCKED: expected server %s, actual server %s. No diagnostic calculations run.",
                  expectedServer, actualServer);
      return;
   }
   if(accountMode != ACCOUNT_TRADE_MODE_DEMO)
   {
      PrintFormat("BLOCKED: account is not DEMO (mode=%I64d). No diagnostic calculations run.",
                  accountMode);
      return;
   }
   if(_Symbol != "XAUUSD")
   {
      PrintFormat("BLOCKED: attach to exact XAUUSD symbol, current chart is %s.", _Symbol);
      return;
   }
   if(accountCurrency != "USD")
   {
      PrintFormat("BLOCKED: expected USD account currency, actual currency is %s.",
                  accountCurrency);
      return;
   }

   if(TestStopDistancePrice <= 0.0 || AdverseSlippagePerSidePrice < 0.0 ||
      OpeningFeePerLotAccountCurrency < 0.0 ||
      RoundTripCommissionPerLotAccountCurrency < 0.0 ||
      StartingEquityAccountCurrency <= 0.0 ||
      MaxRiskFraction <= 0.0 || MaxRiskFraction >= 1.0)
   {
      Print("Invalid inputs. Check stop, costs, equity and risk fraction.");
      return;
   }

   MqlTick quote;
   if(!SymbolInfoTick(_Symbol, quote) || quote.bid <= 0.0 || quote.ask < quote.bid)
   {
      PrintFormat("No valid Bid/Ask quote for %s. Error=%d", _Symbol, GetLastError());
      return;
   }

   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickValueProfit = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_PROFIT);
   double tickValueLoss = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   double contractSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   double volumeMin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double volumeMax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double volumeStep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   long digits = SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double riskBudget = StartingEquityAccountCurrency * MaxRiskFraction;

   if(volumeMin <= 0.0 || volumeStep <= 0.0)
   {
      Print("Invalid broker volume minimum/step. Risk calculation stopped.");
      return;
   }

   Print("=== SILENT RAPID TRADEWILL DEMO READ-ONLY SYMBOL DIAGNOSTIC ===");
   PrintFormat("AccountServer=%s AccountMode=DEMO AccountCurrency=%s Leverage=1:%I64d",
               actualServer, accountCurrency, AccountInfoInteger(ACCOUNT_LEVERAGE));
   PrintFormat("Symbol=%s AccountCurrency=%s Bid=%s Ask=%s QuoteTimeMsc=%I64d",
               _Symbol, AccountInfoString(ACCOUNT_CURRENCY),
               DoubleToString(quote.bid, (int)digits),
               DoubleToString(quote.ask, (int)digits), quote.time_msc);
   PrintFormat("Digits=%d Point=%.10f TickSize=%.10f TickValue=%.10f TickValueProfit=%.10f TickValueLoss=%.10f ContractSize=%.5f",
               (int)digits, point, tickSize, tickValue, tickValueProfit,
               tickValueLoss, contractSize);
   PrintFormat("VolumeMin=%.4f VolumeMax=%.4f VolumeStep=%.4f SpreadPrice=%.10f SpreadPoints=%.2f",
               volumeMin, volumeMax, volumeStep, quote.ask - quote.bid,
               point > 0.0 ? (quote.ask - quote.bid) / point : 0.0);
   PrintIntegerProperty("CalculationMode", SYMBOL_TRADE_CALC_MODE);
   PrintIntegerProperty("TradeMode", SYMBOL_TRADE_MODE);
   PrintIntegerProperty("StopsLevelPoints", SYMBOL_TRADE_STOPS_LEVEL);
   PrintIntegerProperty("FreezeLevelPoints", SYMBOL_TRADE_FREEZE_LEVEL);
   PrintIntegerProperty("ExecutionMode", SYMBOL_TRADE_EXEMODE);
   PrintIntegerProperty("FillingModeFlags", SYMBOL_FILLING_MODE);
   PrintIntegerProperty("SwapMode", SYMBOL_SWAP_MODE);
   PrintDoubleProperty("SwapLong", SYMBOL_SWAP_LONG);
   PrintDoubleProperty("SwapShort", SYMBOL_SWAP_SHORT);

   PrintFormat("Risk inputs: equity=%.2f risk_fraction=%.4f risk_budget=%.5f stop_distance=%.5f slippage_per_side=%.5f opening_fee_per_lot=%.5f round_trip_commission_per_lot=%.5f",
               StartingEquityAccountCurrency, MaxRiskFraction, riskBudget,
               TestStopDistancePrice, AdverseSlippagePerSidePrice,
               OpeningFeePerLotAccountCurrency, RoundTripCommissionPerLotAccountCurrency);

   // Entry references use the executable side: Ask for BUY, Bid for SELL.
   double buyOpen = quote.ask;
   double sellOpen = quote.bid;
   double buyStop = buyOpen - TestStopDistancePrice;
   double sellStop = sellOpen + TestStopDistancePrice;

   PrintRiskCase("MIN_VOLUME_BUY", ORDER_TYPE_BUY, volumeMin, buyOpen, buyStop,
                 OpeningFeePerLotAccountCurrency, RoundTripCommissionPerLotAccountCurrency,
                 AdverseSlippagePerSidePrice, riskBudget);
   PrintRiskCase("MIN_VOLUME_SELL", ORDER_TYPE_SELL, volumeMin, sellOpen, sellStop,
                 OpeningFeePerLotAccountCurrency, RoundTripCommissionPerLotAccountCurrency,
                 AdverseSlippagePerSidePrice, riskBudget);

   double standardBuyLoss = 0.0;
   double standardSellLoss = 0.0;
   if(CalcStopLoss(ORDER_TYPE_BUY, 1.0, buyOpen, buyStop, standardBuyLoss))
      PrintFormat("ONE_LOT_BUY_GROSS_STOP_LOSS=%.5f account_currency", standardBuyLoss);
   if(CalcStopLoss(ORDER_TYPE_SELL, 1.0, sellOpen, sellStop, standardSellLoss))
      PrintFormat("ONE_LOT_SELL_GROSS_STOP_LOSS=%.5f account_currency", standardSellLoss);

   double margin = 0.0;
   ResetLastError();
   if(OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, volumeMin, buyOpen, margin))
      PrintFormat("MIN_VOLUME_BUY_ESTIMATED_MARGIN=%.5f account_currency", margin);
   else
      PrintFormat("OrderCalcMargin failed error=%d", GetLastError());

   Print("Interpretation: use MIN_VOLUME risk lines as the key 1% check. If both say REJECT, minimum lot cannot satisfy this stop/risk configuration. Tick value zero is not zero risk. OrderCalcProfit/OrderCalcMargin are estimates and exclude broker fees unless separately added. No orders were sent.");
   Print("=== END TRADEWILL DEMO DIAGNOSTIC ===");
}
//+------------------------------------------------------------------+
