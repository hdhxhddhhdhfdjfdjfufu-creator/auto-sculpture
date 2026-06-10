const DAYS=[
  {d:1,screen:7.6,unlock:112,step:3247,sleep:5.2},
  {d:2,screen:5.1,unlock:78, step:8126,sleep:7.1},
  {d:3,screen:9.3,unlock:143,step:2561,sleep:4.3},
  {d:4,screen:6.8,unlock:105,step:6432,sleep:6.0},
  {d:5,screen:4.2,unlock:63, step:10254,sleep:7.6},
  {d:6,screen:11.2,unlock:187,step:1876,sleep:3.8},
  {d:7,screen:8.7,unlock:112,step:16857,sleep:9.3}
];

const I18N={
  zh:{
    subtitle:"被数据塑造的身体",
    meta:"七日程序生成雕塑 · Accademia di Belle Arti di Brera, Milano · 2026",
    k_concept:"概念", h_concept:"被数据雕刻的身体",
    p_concept:"这件作品采集我连续七天的个人行为数据,并将其转译为一系列由算法生成的雕塑。身体不再只由肢体经验塑造,而是被数据、设备与不可见的系统持续雕刻——屏幕时间、解锁次数、步数与睡眠,共同决定每一天石块的体量、孔洞、高度与塌陷。",
    k_series:"七日序列", h_series:"七天,七块石头",
    hint_series:"点击任意一天,把它的数据载入下方的交互模型。",
    k_interact:"交互", h_interact:"拖动数据,雕刻石块",
    hint_interact:"拖动四个滑块,或点上方任意一天;右侧石块剪影会按脚本相同的映射逻辑实时改变形态。",
    d_screen:"屏幕时间", d_unlock:"解锁次数", d_step:"步数", d_sleep:"睡眠",
    e_volume:"体量", e_frag:"表面碎裂", e_elong:"竖向拉伸", e_collapse:"塌陷 / 疲惫",
    k_map:"映射规则", h_map:"四项数据如何塑形", th_data:"行为数据", th_effect:"形态影响",
    k_proc:"技术过程", h_proc:"生成管线",
    proc:["Metaball 中央脊柱强制连通,生成厚重竖向主体","Voxel Remesh 融合为单一封闭实体","表面采样布尔挖孔:大穿孔 / 中空洞 / 密集腐蚀孔","多层 Voronoi 与 Clouds 位移制造风化侵蚀","愈合重网格修复破损,保证可打印的水密实体","石膏材质 + 三点布光 + Cycles 渲染 + 导出 STL"],
    f_code:"源代码与脚本", f_inst:"布雷拉美术学院 · 雕塑"
  },
  en:{
    subtitle:"Body Shaped by Data",
    meta:"A seven-day procedural sculpture · Accademia di Belle Arti di Brera, Milan · 2026",
    k_concept:"Concept", h_concept:"A body carved by data",
    p_concept:"This project collects my personal behavioral data over seven consecutive days and translates it into a series of algorithmically generated sculptures. The body is no longer shaped by physical experience alone, but continuously sculpted by data, devices, and invisible systems — screen time, unlocks, steps, and sleep together decide each day's mass, cavities, height, and collapse.",
    k_series:"Seven-day series", h_series:"Seven days, seven stones",
    hint_series:"Click any day to load its data into the interactive model below.",
    k_interact:"Interactive", h_interact:"Drag the data, carve the stone",
    hint_interact:"Move the four sliders, or click a day above; the silhouette on the right reshapes in real time, using the same mapping the script applies.",
    d_screen:"Screen time", d_unlock:"Unlocks", d_step:"Steps", d_sleep:"Sleep",
    e_volume:"Mass", e_frag:"Surface fragmentation", e_elong:"Vertical elongation", e_collapse:"Collapse / fatigue",
    k_map:"Mapping rules", h_map:"How four metrics give form", th_data:"Behavioral data", th_effect:"Effect on form",
    k_proc:"Process", h_proc:"Generation pipeline",
    proc:["A central metaball spine forced to connect into one heavy vertical mass","Voxel remesh fuses it into a single watertight solid","Surface-sampled boolean cuts: large bores, mid cavities, dense erosion pores","Layered Voronoi & Clouds displacement for weathering","A healing remesh repairs tears for a printable watertight body","Plaster material + three-point lighting + Cycles render + STL export"],
    f_code:"Source code & scripts", f_inst:"Brera Academy of Fine Arts · Sculpture"
  },
  it:{
    subtitle:"Il corpo plasmato dai dati",
    meta:"Scultura procedurale di sette giorni · Accademia di Belle Arti di Brera, Milano · 2026",
    k_concept:"Concetto", h_concept:"Un corpo scolpito dai dati",
    p_concept:"Quest'opera raccoglie i miei dati comportamentali personali per sette giorni consecutivi e li traduce in una serie di sculture generate algoritmicamente. Il corpo non è più plasmato dalla sola esperienza fisica, ma scolpito di continuo da dati, dispositivi e sistemi invisibili: tempo di schermo, sblocchi, passi e sonno determinano insieme massa, cavità, altezza e cedimento di ogni giorno.",
    k_series:"Serie di sette giorni", h_series:"Sette giorni, sette pietre",
    hint_series:"Clicca un giorno per caricarne i dati nel modello interattivo qui sotto.",
    k_interact:"Interattivo", h_interact:"Trascina i dati, scolpisci la pietra",
    hint_interact:"Muovi i quattro cursori, o clicca un giorno sopra; la sagoma a destra si rimodella in tempo reale con la stessa mappatura dello script.",
    d_screen:"Tempo di schermo", d_unlock:"Sblocchi", d_step:"Passi", d_sleep:"Sonno",
    e_volume:"Massa", e_frag:"Frammentazione superficiale", e_elong:"Allungamento verticale", e_collapse:"Cedimento / stanchezza",
    k_map:"Regole di mappatura", h_map:"Come quattro parametri danno forma", th_data:"Dato comportamentale", th_effect:"Effetto sulla forma",
    k_proc:"Processo", h_proc:"Pipeline generativa",
    proc:["Una spina dorsale di metaball, forzata a connettersi in un'unica massa verticale","Il voxel remesh la fonde in un solido unico e a tenuta stagna","Tagli booleani campionati sulla superficie: fori grandi, cavità medie, pori d'erosione fitti","Spostamento a strati Voronoi e Clouds per l'erosione","Un remesh di guarigione ripara le rotture per un corpo stampabile","Materiale gesso + illuminazione a tre punti + rendering Cycles + esportazione STL"],
    f_code:"Codice e script", f_inst:"Accademia di Brera · Scultura"
  }
};

const WORDS={
  zh:{v:["单薄","适中","厚重"],f:["稀疏","中等","密布"],e:["低矮","匀称","高耸"],c:["挺立","略显疲惫","塌陷"],
      tpl:(v,f,e,c)=>`屏幕时间堆出${v}的体量,解锁让表面${f}地碎裂,步数将它${e}地拉起,睡眠则让它${c}。`},
  en:{v:["slight","moderate","heavy"],f:["sparsely","moderately","densely"],e:["low","balanced","towering"],c:["upright","a little weary","collapsed"],
      tpl:(v,f,e,c)=>`Screen time builds a ${v} mass; unlocks fracture the surface ${f}; steps pull it ${e}; sleep leaves it ${c}.`},
  it:{v:["esile","moderata","pesante"],f:["in modo rado","moderatamente","fittamente"],e:["bassa","equilibrata","slanciata"],c:["eretto","un po' affaticato","ceduto"],
      tpl:(v,f,e,c)=>`Il tempo di schermo costruisce una massa ${v}; gli sblocchi frammentano la superficie ${f}; i passi la rendono ${e}; il sonno la lascia ${c}.`}
};

let lang="zh";
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const remap=(v,a,b,c,d)=>{let t=clamp((v-a)/(b-a),0,1);return c+t*(d-c)};
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function band(v,lo,hi){return v<lo?0:v>hi?2:1}

const SEG=7, baseSeg=[], pr=mulberry32(7);
for(let i=0;i<SEG;i++) baseSeg.push({ax:pr()*2-1, rr:0.82+pr()*0.4});
const baseHoles=[], ph=mulberry32(99);
for(let k=0;k<46;k++) baseHoles.push({u:ph()*2-1, v:ph(), s:ph()});

const $=id=>document.getElementById(id);
let screen_, unlock_, step_, sleep_;

function render(){
  const screen=+screen_.value, unlock=+unlock_.value, step=+step_.value, sleep=+sleep_.value;
  $("v_screen").textContent=screen.toFixed(1);
  $("v_unlock").textContent=Math.round(unlock);
  $("v_step").textContent=Math.round(step).toLocaleString();
  $("v_sleep").textContent=sleep.toFixed(1);

  const VOL=remap(screen,3,12,0.85,1.30);
  const FRAG=remap(unlock,50,200,0.6,1.9);
  const ELONG=remap(step,1500,17000,0.85,1.6);
  const COL=remap(sleep,4,8.5,1.0,0.0);
  $("f_v").textContent=VOL.toFixed(2);
  $("f_f").textContent=FRAG.toFixed(2);
  $("f_e").textContent=ELONG.toFixed(2);
  $("f_c").textContent=COL.toFixed(2);

  const cx0=110, groundY=372;
  const colH=200*ELONG*VOL*(1-0.22*COL);
  let body="";
  for(let i=0;i<SEG;i++){
    const t=i/(SEG-1);
    const cy=groundY - t*colH;
    const taper=1-0.30*Math.abs(t-0.5)*2;
    const widen=1+COL*0.55*(1-t);
    const rx=30*VOL*taper*widen*baseSeg[i].rr;
    const ry=(colH/SEG)*0.95*baseSeg[i].rr;
    const lean=COL*14*t;
    const cx=cx0 + baseSeg[i].ax*10 + lean;
    body+=`<ellipse cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" fill="#fff"/>`;
  }
  $("mbody").innerHTML=body;

  const nH=Math.round(FRAG*13);
  let holes="",rims="";
  for(let k=0;k<nH && k<baseHoles.length;k++){
    const hh=baseHoles[k], t=0.08+hh.v*0.84, cy=groundY - t*colH;
    const taper=1-0.30*Math.abs(t-0.5)*2;
    const cx=cx0 + hh.u*(26*VOL*taper) + COL*14*t;
    const r=1.8+hh.s*5.5;
    holes+=`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${r.toFixed(1)}" fill="#000"/>`;
    rims+=`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(r+0.6).toFixed(1)}"/>`;
  }
  $("mholes").innerHTML=holes; $("rims").innerHTML=rims;

  const w=WORDS[lang];
  $("livedesc").textContent=w.tpl(
    w.v[band(VOL,0.95,1.15)], w.f[band(FRAG,0.9,1.4)], w.e[band(ELONG,0.95,1.25)], w.c[band(COL,0.3,0.7)]);
}

function loadDay(day){
  screen_.value=day.screen; unlock_.value=day.unlock; step_.value=day.step; sleep_.value=day.sleep;
  document.querySelectorAll(".day").forEach(el=>el.classList.toggle("sel", +el.dataset.d===day.d));
  render();
}

function buildGallery(){
  $("grid7").innerHTML=DAYS.map(dd=>
    `<div class="day" data-d="${dd.d}"><img src="images/day${dd.d}.jpg" alt="Day ${dd.d}" loading="lazy"><div class="lab">DAY ${dd.d}</div></div>`
  ).join("");
  document.querySelectorAll(".day").forEach(el=>el.addEventListener("click",()=>loadDay(DAYS[+el.dataset.d-1])));
}

function applyLang(){
  document.documentElement.lang=lang;
  const dict=I18N[lang];
  document.querySelectorAll("[data-k]").forEach(el=>{const k=el.getAttribute("data-k"); if(dict[k]!==undefined) el.textContent=dict[k];});
  $("proc").innerHTML=dict.proc.map(s=>`<li>${s}</li>`).join("");
  render();
}

function init(){
  screen_=$("screen"); unlock_=$("unlock"); step_=$("step"); sleep_=$("sleep");
  [screen_,unlock_,step_,sleep_].forEach(el=>el.addEventListener("input",()=>{
    document.querySelectorAll(".day").forEach(x=>x.classList.remove("sel")); render();
  }));
  document.querySelectorAll(".langs button").forEach(b=>b.addEventListener("click",()=>{
    document.querySelectorAll(".langs button").forEach(x=>x.classList.remove("on"));
    b.classList.add("on"); lang=b.getAttribute("data-lang"); applyLang();
  }));
  buildGallery();
  applyLang();
  loadDay(DAYS[0]);
}

if(document.readyState!=="loading"){ init(); }
else{ document.addEventListener("DOMContentLoaded", init); }
