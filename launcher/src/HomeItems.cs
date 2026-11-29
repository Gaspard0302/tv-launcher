using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;

// A shortcut card defined in home.json: a website, Stremio, or an installed
// app under its own name (for TV Plus, optionally tuned to a channel number).
public sealed class Shortcut
{
 public string Id {get;set;}
 public string Name {get;set;}
 public string Kind {get;set;}
 public string Url {get;set;}
 public string Caption {get;set;}
 public string Asset {get;set;}
 public string Logo {get;set;}
 public string Background {get;set;}
 public bool HideName {get;set;}
 public bool CenterLogo {get;set;}
 public string AppId {get;set;}
 public string Channel {get;set;}
}

public sealed class HomeConfig
{
 public List<Shortcut> Shortcuts {get;set;}=new List<Shortcut>();
 public List<string> DefaultOrder {get;set;}=new List<string>();
 public WeatherPlace Weather {get;set;}
}

// One card in the grid. Key is "app:<app id>" or "shortcut:<shortcut id>".
public sealed class HomeItem
{
 public string Key,Name,Caption,Kind,Url,Background,Asset,Logo,AppId,Channel;
 public LibraryApp App;
 public Shortcut Shortcut;
}

public static class HomeItems
{
 public const int Columns=5;
 static readonly string[] Kinds={"web","stremio","app"};
 static bool SafeAsset(string path)=>path==null||path!=""&&!Path.IsPathRooted(path)&&!path.Contains("..");
 static bool ChannelNumber(string n)=>n.Length>=1&&n.Length<=5&&n.All(char.IsDigit);

 public static HomeConfig LoadConfig(string path)
 {
  var config=JsonSerializer.Deserialize<HomeConfig>(File.ReadAllText(path));
  if(config==null)throw new InvalidDataException("Home config is empty.");
  config.Shortcuts??=new List<Shortcut>();config.DefaultOrder??=new List<string>();
  var ids=new HashSet<string>();
  foreach(var s in config.Shortcuts)
  {
   if(string.IsNullOrWhiteSpace(s.Id)||string.IsNullOrWhiteSpace(s.Name)||!ids.Add(s.Id)||Array.IndexOf(Kinds,s.Kind)<0)
    throw new InvalidDataException("Invalid shortcut entry.");
   if(!SafeAsset(s.Asset)||!SafeAsset(s.Logo))
    throw new InvalidDataException("Invalid shortcut artwork.");
   if(s.Kind=="app"&&string.IsNullOrWhiteSpace(s.AppId))
    throw new InvalidDataException("App shortcuts need an AppId.");
   if(s.Channel!=null&&(s.Kind!="app"||!ChannelNumber(s.Channel)))
    throw new InvalidDataException("Channel must be a channel number on an app shortcut.");
   if(s.Kind=="web"&&!string.IsNullOrEmpty(s.Url)&&!s.Url.StartsWith("https://")&&!s.Url.StartsWith("http://"))
    throw new InvalidDataException("Website shortcuts need an http(s) address.");
  }
  if(config.Weather!=null&&!global::Weather.Valid(config.Weather))
   throw new InvalidDataException("Weather needs a Name, Latitude and Longitude.");
  return config;
 }

 public static List<HomeItem> Build(List<LibraryApp> apps,HomeConfig config)
 {
  var items=new List<HomeItem>();
  foreach(var s in config.Shortcuts)
  {
   items.Add(new HomeItem{Key="shortcut:"+s.Id,Name=s.Name,Caption=s.Caption??"",Kind=s.Kind,Url=s.Url??"",
    Asset=s.Asset,Logo=s.Logo,AppId=s.AppId,Channel=s.Channel,
    Background=s.Background??(s.Kind=="web"?"#1E5BB8":"#4B2FA8"),Shortcut=s});
  }
  foreach(var a in apps)
   items.Add(new HomeItem{Key="app:"+a.Id,Name=a.Name,Caption=a.Description??"",Kind="app",Url="",Background=a.Background,App=a});
  return items;
 }

 // Saved order first, then the configured defaults, then everything else in
 // catalog order. Unknown or duplicate keys are dropped, so a stale saved
 // order after an app is removed never breaks the grid.
 public static List<string> Order(IList<string> keys,IEnumerable<string> saved,IEnumerable<string> defaults)
 {
  var known=new HashSet<string>(keys);var result=new List<string>();var seen=new HashSet<string>();
  foreach(var source in new[]{saved??Enumerable.Empty<string>(),defaults??Enumerable.Empty<string>(),keys})
   foreach(var key in source)
    if(key!=null&&known.Contains(key)&&seen.Add(key))result.Add(key);
  return result;
 }

 public static List<string> ParseOrder(string text)=>
  text.Split('\n').Select(l=>l.Trim()).Where(l=>l.Length>0).ToList();
 public static string SerializeOrder(IEnumerable<string> keys)=>string.Join("\n",keys)+"\n";

 // Grid focus movement. Returns -1 when Up leaves the top row.
 public static int Move(int count,int index,string key,int columns=Columns)
 {
  if(count<=0)return -1;
  index=Math.Clamp(index,0,count-1);int col=index%columns;
  if(key=="Left")return col>0?index-1:index;
  if(key=="Right")return col<columns-1&&index+1<count?index+1:index;
  if(key=="Up")return index>=columns?index-columns:-1;
  if(key=="Down")
  {
   int rowStart=index-col+columns;
   return rowStart<count?Math.Min(index+columns,count-1):index;
  }
  return index;
 }

 public static void MoveItem<T>(List<T> list,int from,int to)
 {
  if(from==to||from<0||to<0||from>=list.Count||to>=list.Count)return;
  var item=list[from];list.RemoveAt(from);list.Insert(to,item);
 }
}
