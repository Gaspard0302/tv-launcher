using System;
using System.Globalization;
using System.IO;
using System.Text.Json;

// Optional weather line under the clock. Open-Meteo needs no account or key.
public sealed class WeatherPlace
{
 public string Name {get;set;}
 public double Latitude {get;set;}
 public double Longitude {get;set;}
}

public sealed class WeatherNow
{
 public int Temperature;
 public string Condition,Icon;
}

public static class Weather
{
 public static string Url(WeatherPlace place)=>
  "https://api.open-meteo.com/v1/forecast?latitude="+place.Latitude.ToString("0.####",CultureInfo.InvariantCulture)+
  "&longitude="+place.Longitude.ToString("0.####",CultureInfo.InvariantCulture)+"&current=temperature_2m,weather_code,is_day&timezone=auto";

 public static bool Valid(WeatherPlace place)=>place!=null&&!string.IsNullOrWhiteSpace(place.Name)&&
  place.Latitude>=-90&&place.Latitude<=90&&place.Longitude>=-180&&place.Longitude<=180;

 public static WeatherNow Parse(string json)
 {
  using var doc=JsonDocument.Parse(json);
  var current=doc.RootElement.GetProperty("current");
  int code=current.GetProperty("weather_code").GetInt32();
  bool day=!current.TryGetProperty("is_day",out var isDay)||isDay.GetInt32()!=0;
  var (condition,icon)=Describe(code,day);
  return new WeatherNow{Temperature=(int)Math.Round(current.GetProperty("temperature_2m").GetDouble(),MidpointRounding.AwayFromZero),Condition=condition,Icon=icon};
 }

 // WMO weather interpretation codes, grouped to the icons we draw.
 public static (string,string) Describe(int code,bool day)
 {
  if(code==0)return ("Clear",day?"sun":"moon");
  if(code==1||code==2)return ("Partly cloudy",day?"partly":"partly-night");
  if(code==3)return ("Cloudy","cloud");
  if(code==45||code==48)return ("Fog","fog");
  if(code>=51&&code<=67||code>=80&&code<=82)return (code<=57?"Drizzle":"Rain","rain");
  if(code>=71&&code<=77||code==85||code==86)return ("Snow","snow");
  if(code>=95&&code<=99)return ("Storm","storm");
  throw new InvalidDataException("Unknown weather code.");
 }
}
