export type Severity = "mild" | "moderate" | "severe";
export type AlertStatus = "open" | "acknowledged";
export const trendData = [
  {day:"Nov 20",reports:12},{day:"Nov 21",reports:14},{day:"Nov 22",reports:11},{day:"Nov 23",reports:15},
  {day:"Nov 24",reports:13},{day:"Nov 25",reports:17},{day:"Nov 26",reports:16},{day:"Nov 27",reports:14},
  {day:"Nov 28",reports:18},{day:"Nov 29",reports:17},{day:"Nov 30",reports:20},{day:"Dec 01",reports:18},
  {day:"Dec 02",reports:21},{day:"Dec 03",reports:19},{day:"Dec 04",reports:22},{day:"Dec 05",reports:20},
  {day:"Dec 06",reports:24},{day:"Dec 07",reports:22},{day:"Dec 08",reports:23},{day:"Dec 09",reports:26},
  {day:"Dec 10",reports:24},{day:"Dec 11",reports:28},{day:"Dec 12",reports:25},{day:"Dec 13",reports:31},
  {day:"Dec 14",reports:29},{day:"Dec 15",reports:34},{day:"Dec 16",reports:42},{day:"Dec 17",reports:58},
  {day:"Dec 18",reports:71},{day:"Dec 19",reports:83}
];
export const topTerms = [
  {term:"Nausea",count:58},{term:"Dizziness",count:46},{term:"Headache",count:39},
  {term:"Skin rash",count:27},{term:"Vomiting",count:22}
];
export const initialAlerts = [
  {id:"AL-2048",drug:"Amoxicillin",term:"Skin rash",baselineRate:1.2,currentRate:5.0,ratio:4.2,count:19,windowHours:48,severity:"high",status:"open",firstSeen:"Today, 09:30"},
  {id:"AL-2043",drug:"Dolo 650",term:"Dizziness",baselineRate:2.1,currentRate:6.8,ratio:3.2,count:31,windowHours:72,severity:"medium",status:"open",firstSeen:"Today, 08:12"},
  {id:"AL-2031",drug:"Azithromycin",term:"Nausea",baselineRate:1.8,currentRate:3.1,ratio:1.7,count:14,windowHours:48,severity:"low",status:"acknowledged",firstSeen:"Yesterday, 16:40"}
] as const;
export const reports = [
  {id:"SR-10942",drug:"Dolo 650",term:"Dizziness",severity:"Mild",city:"Chennai",time:"10:42 AM"},
  {id:"SR-10941",drug:"Amoxicillin",term:"Skin rash",severity:"Moderate",city:"Coimbatore",time:"10:18 AM"},
  {id:"SR-10940",drug:"Azithromycin",term:"Nausea",severity:"Mild",city:"Chennai",time:"09:56 AM"},
  {id:"SR-10939",drug:"Cetirizine",term:"Drowsiness",severity:"Moderate",city:"Madurai",time:"09:31 AM"},
  {id:"SR-10938",drug:"Dolo 650",term:"Vomiting",severity:"Severe",city:"Salem",time:"09:04 AM"}
];
export const dictionary = [
  ["chakkar","Dizziness","Dawa lene ke baad chakkar aa raha hai"],
  ["ulti","Vomiting","Subah se do baar ulti hui"],
  ["ghabrahat","Anxiety","Tablet ke baad ghabrahat mehsoos hui"],
  ["sar dard","Headache","Sar dard lagataar ho raha hai"],
  ["pet dard","Abdominal pain","Dawa ke baad pet dard shuru hua"],
  ["daane","Skin rash","Haath par chhote daane aa gaye"],
  ["khujli","Itching","Skin par khujli ho rahi hai"],
  ["neend aana","Drowsiness","Dawa ke baad bahut neend aa rahi hai"],
  ["kamzori","Weakness","Aaj kaafi kamzori lag rahi hai"],
  ["saans phoolna","Shortness of breath","Seedhi chadhte waqt saans phool rahi hai"],
  ["bukhar","Fever","Raat se bukhar aa raha hai"],
  ["sujan","Swelling","Pair mein halki sujan hai"]
];