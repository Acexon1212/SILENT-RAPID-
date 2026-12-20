// SILENT RAPID - quote collector only. NO TRADING / NO ORDER SEND.
#property strict
#property version   "0.10"
#property description "Exports Bid/Ask ticks for SILENT RAPID research; never places trades."

input string OutputFile = "SilentRapid_XAUUSD_ticks.csv";
input bool   WriteHeader = true;

int fileHandle = INVALID_HANDLE;
long lastTimeMsc = 0;

int OnInit()
{
   fileHandle = FileOpen(OutputFile, FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON, ',');
   if(fileHandle == INVALID_HANDLE)
   {
      Print("SILENT RAPID collector: FileOpen failed. Error=", GetLastError());
      return INIT_FAILED;
   }

   if(FileSize(fileHandle) == 0 && WriteHeader)
      FileWrite(fileHandle, "time_msc", "bid", "ask", "last", "volume", "flags");

   FileSeek(fileHandle, 0, SEEK_END);
   Print("SILENT RAPID quote collector started. It does not trade.");
   return INIT_SUCCEEDED;
}

void OnTick()
{
   MqlTick quote;
   if(!SymbolInfoTick(_Symbol, quote))
      return;

   if(quote.time_msc <= 0 || quote.time_msc == lastTimeMsc)
      return;

   lastTimeMsc = quote.time_msc;
   FileWrite(
      fileHandle,
      (string)quote.time_msc,
      DoubleToString(quote.bid, _Digits),
      DoubleToString(quote.ask, _Digits),
      DoubleToString(quote.last, _Digits),
      (string)quote.volume,
      (string)quote.flags
   );
   FileFlush(fileHandle);
}

void OnDeinit(const int reason)
{
   if(fileHandle != INVALID_HANDLE)
   {
      FileFlush(fileHandle);
      FileClose(fileHandle);
      fileHandle = INVALID_HANDLE;
   }
   Print("SILENT RAPID quote collector stopped. Reason=", reason);
}
