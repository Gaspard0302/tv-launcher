using System;
using System.Globalization;

public static class SettingValues
{
 public static int ReadOrUnavailable(Func<int> read)
 {
  try{return read();}catch{return -1;}
 }
 static bool Number(string text,out double value)=>double.TryParse(text,NumberStyles.Float,CultureInfo.InvariantCulture,out value)&&double.IsFinite(value);
 public static bool Equivalent(string expected,string actual)
 {
  if(Number(expected,out var a)&&Number(actual,out var b))return Math.Abs(a-b)<=1e-6*Math.Max(1,Math.Max(Math.Abs(a),Math.Abs(b)));
  return string.Equals(expected,actual,StringComparison.Ordinal);
 }
 public static bool TryToggle(string current,out string next)
 {
  next="";
  if(!Number(current,out var n)||(n!=0&&n!=1))return false;
  next=n==0?"1":"0";return true;
 }
 public static bool ValidRange(double min,double max,double step)=>double.IsFinite(min)&&double.IsFinite(max)&&double.IsFinite(step)&&max>min&&step>0&&step<=max-min;
 public static bool TryNext(string current,double min,double max,double step,out string next)
 {
  next="";
  if(!ValidRange(min,max,step)||!Number(current,out var n)||n<min||n>max)return false;
  double index=(n-min)/step;
  if(Math.Abs(index-Math.Round(index))>1e-6)return false;
  double value=n+step;
  next=(value>max+1e-6?min:Math.Min(value,max)).ToString(CultureInfo.InvariantCulture);
  return true;
 }
}
