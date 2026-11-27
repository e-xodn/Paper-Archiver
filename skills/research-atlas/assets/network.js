// Inlined into the offline Atlas by its builder; paper strings are text, never markup.
let networkSize=null, networkSizeObserver=null;
function network(edges,seeds,topic) {
  const pairs=edges.map(endpoints), ids=[...new Set([...seeds,...pairs.flat()])];
  const neighbors=new Map(ids.map(id=>[id,new Set()]));
  for(const [a,b] of pairs){neighbors.get(a).add(b);neighbors.get(b).add(a);}
  ids.sort((a,b)=>neighbors.get(b).size-neighbors.get(a).size || Number(seeds.has(b))-Number(seeds.has(a)) || a.localeCompare(b));
  const root=ids[0], W=920,H=580, cx=W/2,cy=252;
  const positions=new Map([[root,[cx,cy]]]);
  // Concentric rings keep labels separated; the first ring holds the highest-degree neighbors.
  const rest=ids.slice(1).sort((a,b)=>Number(neighbors.get(root).has(b))-Number(neighbors.get(root).has(a)));
  for(let start=0,ring=1;start<rest.length;ring++){
    const row=rest.slice(start,start+8*ring);
    row.forEach((id,i)=>{const angle=-Math.PI/2+2*Math.PI*i/row.length;
      positions.set(id,[cx+ring*295*Math.cos(angle),cy+ring*156*Math.sin(angle)]);});
    start+=row.length;
  }
  const initial=new Map([...positions].map(([k,p])=>[k,[...p]]));
  const shell=elem("div",null,view);shell.className="map-shell";
  const rail=elem("aside",null,shell);rail.className="map-rail";
  const area=elem("div",null,shell);area.className="map-field";
  const toolsRow=elem("nav",null,area);toolsRow.className="map-tools";
  elem("h3","Find papers",rail);
  const finder=elem("input",null,rail);finder.type="search";finder.placeholder="e.g. π0, ACT";finder.setAttribute("aria-label","Find papers in this map");
  const colorLabel=elem("label","Node color",rail), colorMode=elem("select",null,colorLabel);
  for(const [v,l] of [["topic","Selected topic / background work"],["year","Publication year"]])elem("option",l,colorMode).value=v;
  elem("h3","Neighborhood depth",rail);
  const depth=elem("select",null,rail);depth.setAttribute("aria-label","Selected node neighborhood");
  for(const n of [1,2,3])elem("option",n+"-hop neighbors",depth).value=n;
  const spreadLabel=elem("label","Layout spacing",rail),spread=elem("input",null,spreadLabel);spread.type="range";spread.min=65;spread.max=140;spread.value=100;
  const rankTitle=elem("h3","Highly connected papers",rail),results=elem("div",null,rail);
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  const make=(tag,attrs,parent,label)=>{const n=document.createElementNS(svg.namespaceURI,tag);
    for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
    if(label!==undefined)n.textContent=label;parent.append(n);return n;};
  const attr=(n,k,v)=>n.setAttribute(k,v);
  attr(svg,"viewBox","0 0 "+W+" "+H);attr(svg,"role","group");attr(svg,"aria-label",topic+" paper network");
  attr(svg,"width",W);attr(svg,"height",H);attr(svg,"font-family","system-ui, sans-serif");
  svg.style="max-width:100%;display:block;touch-action:none;user-select:none;cursor:grab";
  area.append(svg);
  const bg="#10242d",ink="#eff9f8",accent="#59d6bc",muted="#acc7d1";
  const palette={uses:"#68cbb7",contrasts_with:"#e9aa68",extends:"#80acf3",builds_on:"#c099ee",addresses:"#74bdad",related_topic:"#e0a967",cites:"#9aafe0",combines_with:"#e790af"};
  const color=e=>palette[e.relation]||"#516776";
  const back=make("rect",{width:W,height:H,rx:18,fill:bg},svg);
  const defs=make("defs",{},svg), clip=make("clipPath",{id:"net-clip"},defs);
  const plotClip=make("rect",{x:0,y:76,width:W,height:376},clip);
  const stage=make("g",{"clip-path":"url(#net-clip)"},svg), world=make("g",{},stage);
  const types=[...new Set(edges.map(e=>e.relation))].sort();
  types.forEach((r,i)=>{const marker=make("marker",{id:"net-arrow-"+i,viewBox:"0 0 10 10",refX:9,refY:5,markerWidth:5,markerHeight:5,orient:"auto"},defs);
    make("path",{d:"M0 0 L10 5 L0 10Z",fill:palette[r]||"#516776"},marker);});
  const nodeEls=new Map(), cores=new Map(), edgeEls=[], routes=new Map();
  const radius=id=>id===root?22:13+Math.min(6,neighbors.get(id).size);
  let pinned=null,hover=null,drag=null,suppress=false;
  const baseScale=1/Math.max(1,Math.ceil((Math.sqrt(1+rest.length)-1)/2));
  let scale=baseScale, dx=cx*(1-scale),dy=cy*(1-scale);
  function camera(){attr(world,"transform","translate("+dx+" "+dy+") scale("+scale+")");}
  function highlight(id){
    const seen=new Set([id]);let layer=id?[id]:[];
    for(let j=0;j<Number(depth.value);j++){
      layer=[...new Set(layer.flatMap(n=>[...neighbors.get(n)]))].filter(n=>!seen.has(n));
      layer.forEach(n=>seen.add(n));
    }
    for(const [nid,g] of nodeEls) attr(g,"opacity",!id||seen.has(nid)?1:.26);
    edgeEls.forEach(([g],i)=>attr(g,"opacity",!id||pairs[i].every(n=>seen.has(n))?1:.14));
  }
  function pin(id){pinned=id;highlight(id);paperDetail(byID.get(id));}
  depth.onchange=()=>highlight(pinned);
  const yearColors=["#96c8ff","#d5b5ff","#ffbfa1","#76dcc8","#f6d779","#e0a7bc"];
  const years=[...new Set(ids.map(id=>byID.get(id).year))].sort();
  function listMatches(){
    const q=finder.value.trim().normalize("NFKC").toLowerCase();results.replaceChildren();
    const hits=ids.filter(id=>(graphPaperName(byID.get(id))+" "+byID.get(id).title).normalize("NFKC").toLowerCase().includes(q));
    rankTitle.textContent=q?"Search results · "+hits.length:"Highly connected papers";
    for(const id of hits.slice(0,25))button(results,graphPaperName(byID.get(id))+" · "+neighbors.get(id).size,()=>{
      const [x,y]=positions.get(id);dx=cx-x*scale;dy=cy-y*scale;camera();pin(id);
    });
    if(!hits.length)elem("p","No matching papers.",results);
  }
  finder.oninput=listMatches;
  const same=new Map();
  pairs.forEach(([a,b],i)=>{const k=[a,b].sort().join(":");if(!same.has(k))same.set(k,[]);same.get(k).push(i);});
  for(const order of same.values())order.forEach((idx,j)=>routes.set(idx,(j-(order.length-1)/2)*34));
  edges.forEach((e,i)=>{
    const g=make("g",{role:"button",tabindex:0,cursor:"pointer","aria-label":(relationshipNames[e.relation]||e.relation)+" · "+pairs[i].map(id=>graphPaperName(byID.get(id))).join(" → ")},world);
    const hit=make("path",{fill:"none",stroke:"transparent","stroke-width":18},g);
    const line=make("path",{fill:"none",stroke:color(e),"stroke-width":2.7,"stroke-dasharray":e.evidence.kind==="source_verified"?"none":"6 5","marker-end":"url(#net-arrow-"+types.indexOf(e.relation)+")"},g);
    make("title",{},g,e.evidence.rationale); activateGraphItem(g,()=>{if(!suppress)edgeDetail(e);});edgeEls.push([g,hit,line]);
  });
  for(const id of ids){
    const p=byID.get(id), seed=seeds.has(id),g=make("g",{role:"button",tabindex:0,cursor:"pointer","data-node":id,"aria-label":p.title},world);
    make("title",{},g,p.title+" · "+p.year);
    make("circle",{r:radius(id)+6,fill:seed?"#234e50":"#2c4653"},g);
    cores.set(id,make("circle",{r:radius(id),fill:seed?accent:muted},g));
    const top=positions.get(id)[1]<cy-90 && Math.abs(positions.get(id)[0]-cx)<90;
    const label=(y,size,weight,txt)=>make("text",{x:top?radius(id)+14:0,y,"text-anchor":top?"start":"middle","font-weight":weight,"font-size":size,fill:ink,stroke:bg,"stroke-width":5,"paint-order":"stroke"},g,txt);
    label(top?1:radius(id)+19,16,680,graphPaperName(p));
    label(top?18:radius(id)+36,13,450,[p.year,...values(p,topicAxis).slice(0,1).map(v=>labelFor(topicAxis,v))].join(" · "));
    nodeEls.set(id,g);activateGraphItem(g,()=>{if(!suppress)pin(id);});
    g.onpointerenter=()=>{if(!drag){hover=id;highlight(id);}};
    g.onpointerleave=()=>{hover=null;if(!drag)highlight(pinned);};
  }
  function paint(){
    for(const [id,[x,y]] of positions)attr(nodeEls.get(id),"transform","translate("+x+" "+y+")");
    edgeEls.forEach(([,hit,line],i)=>{
      const [a,b]=pairs[i],[x,y]=positions.get(a),[u,v]=positions.get(b),len=Math.hypot(u-x,v-y)||1,
        nx=(u-x)/len,ny=(v-y)/len,bend=routes.get(i)*(a<b?1:-1);
      const d="M "+(x+nx*(radius(a)+6))+" "+(y+ny*(radius(a)+6))+" Q "+((x+u)/2-ny*bend)+" "+((y+v)/2+nx*bend)+" "+(u-nx*(radius(b)+7))+" "+(v-ny*(radius(b)+7));
      attr(hit,"d",d);attr(line,"d",d);});
    camera();
  }
  const heading=make("g",{},svg), footer=make("g",{},svg);
  const textAt=(x,y,size,weight,txt,fill=ink)=>make("text",{x,y,"font-size":size,"font-weight":weight,fill},y<76?heading:footer,txt);
  textAt(26,28,12,700,"RESEARCH ATLAS   /   "+(model.draft?"LOCAL DRAFT":"REVIEWED"),muted);
  textAt(26,55,20,720,topic+"  ·  Paper network");
  const count=textAt(685,55,14,550,ids.length+" papers   /   "+edges.length+" relationships");
  const rule=make("line",{x1:24,x2:896,y1:462,y2:462,stroke:"#c5d7cf"},footer);
  const kinds=[...new Set(edges.map(e=>e.evidence.kind))];
  types.forEach((r,i)=>{const x=28+(i%5)*174,y=490+Math.floor(i/5)*20;
    make("line",{x1:x,x2:x+22,y1:y-5,y2:y-5,stroke:palette[r]||"#516776","stroke-width":3},footer);
    textAt(x+28,y,14,600,relationshipNames[r]||r);});
  const legend=textAt(28,540,14,500,"",muted);
  function recolor(){
    for(const [id,c] of cores)attr(c,"fill",colorMode.value==="year"?yearColors[years.indexOf(byID.get(id).year)%yearColors.length]:seeds.has(id)?accent:muted);
    legend.replaceChildren();
    if(colorMode.value==="year")years.forEach((y,i)=>make("tspan",{fill:yearColors[i%yearColors.length]},legend,"● "+y+"   "));
    else make("tspan",{},legend,"Teal: selected topic   ·   Gray: related background work   ");
    make("tspan",{},legend," |   "+kinds.map(k=>k==="source_verified"?"Solid: source verified":"Dashed: AI inferred").join("   "));
  }
  colorMode.onchange=recolor;recolor();
  if(archive.proposal?.profile===key)textAt(28,564,13,500,"Profile assignments are unreviewed drafts · node size reflects neighbors in this map.",muted);
  const coord=e=>new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
  function zoom(f,x=cx,y=cy){const s=Math.min(5,Math.max(.15,scale*f));dx=x-(x-dx)*s/scale;dy=y-(y-dy)*s/scale;scale=s;camera();}
  svg.addEventListener("wheel",e=>{e.preventDefault();const p=coord(e);zoom(Math.exp(-Math.sign(e.deltaY)*.14),p.x,p.y);},{passive:false});
  svg.onpointerdown=e=>{if(e.button!==0)return;const p=coord(e);if(p.y<plotClip.y.baseVal.value||p.y>plotClip.y.baseVal.value+plotClip.height.baseVal.value)return;
    drag={pointer:e.pointerId,node:e.target.closest("[data-node]")?.dataset.node,x:p.x,y:p.y,down:p,moved:false};};
  svg.onpointermove=e=>{if(!drag||e.pointerId!==drag.pointer)return;const p=coord(e);
    if(!drag.moved && Math.hypot(p.x-drag.down.x,p.y-drag.down.y)<4)return;
    drag.moved=true;svg.setPointerCapture(e.pointerId);
    if(drag.node){const pos=positions.get(drag.node);pos[0]+=(p.x-drag.x)/scale;pos[1]+=(p.y-drag.y)/scale;paint();}
    else{dx+=p.x-drag.x;dy+=p.y-drag.y;camera();}drag.x=p.x;drag.y=p.y;};
  function finish(){if(drag?.moved){suppress=true;setTimeout(()=>{suppress=false;},0);}drag=null;highlight(hover||pinned);}
  svg.onpointerup=svg.onpointercancel=finish;
  svg.onpointerleave=()=>{if(drag&&!drag.moved)finish();};
  button(toolsRow,"− Zoom out",()=>zoom(1/1.25));button(toolsRow,"+ Zoom in",()=>zoom(1.25));
  let frame=0,ticks=0;
  const velocity=new Map(ids.map(id=>[id,[0,0]]));
  const motion=button(toolsRow,"Auto layout",()=>{if(frame)halt();else run();});
  function halt(){cancelAnimationFrame(frame);frame=0;motion.textContent="Auto layout";motion.setAttribute("aria-pressed","false");}
  function step(){
    if(!svg.isConnected || ++ticks>190){halt();return;}
    const gap=Number(spread.value)/100, damp=.76;
    for(const id of ids){const [x,y]=positions.get(id),v=velocity.get(id);
      v[0]+=(cx-x)*.0015;v[1]+=(cy-y)*.0025;}
    // Deterministic bounded repulsion; avoid quadratic work on large profiles.
    const stride=Math.max(1,Math.ceil(ids.length/160));
    for(let i=0;i<ids.length;i++)for(let j=i+1+(ticks%stride);j<ids.length;j+=stride){
      const a=positions.get(ids[i]),b=positions.get(ids[j]),x=a[0]-b[0]||.01,y=a[1]-b[1]||.01,d=Math.max(18,Math.hypot(x,y)),k=10000*gap*gap/(d*d*d);
      const va=velocity.get(ids[i]),vb=velocity.get(ids[j]);va[0]+=x*k;va[1]+=y*k;vb[0]-=x*k;vb[1]-=y*k;}
    for(const [s,t] of pairs){const a=positions.get(s),b=positions.get(t),x=b[0]-a[0],y=b[1]-a[1],d=Math.max(1,Math.hypot(x,y)),k=.014*(d-185*gap)/d;
      const va=velocity.get(s),vb=velocity.get(t);va[0]+=x*k;va[1]+=y*k;vb[0]-=x*k;vb[1]-=y*k;}
    for(const id of ids){const v=velocity.get(id),p=positions.get(id);v[0]*=damp;v[1]*=damp;
      if(id!==drag?.node && id!==pinned){p[0]+=Math.max(-5,Math.min(5,v[0]));p[1]+=Math.max(-5,Math.min(5,v[1]));}}
    paint();frame=requestAnimationFrame(step);
  }
  function run(){halt();ticks=0;motion.textContent="Stop layout";motion.setAttribute("aria-pressed","true");frame=requestAnimationFrame(step);}
  spread.oninput=run;
  button(toolsRow,"Reset layout",()=>{halt();spread.value=100;for(const [id,pos] of initial){positions.set(id,[...pos]);velocity.set(id,[0,0]);}scale=baseScale;dx=cx*(1-scale);dy=cy*(1-scale);pinned=hover=null;detail.classList.remove("open");highlight(null);paint();});
  // Change the extent around the current camera, not the zoom or node positions.
  function fitFrame(){
    let w=W,h=H;
    if(networkSize){
      const box=svg.getBoundingClientRect();
      const unit=Math.min(networkSize.unit,box.width/W,box.height/360);
      if(!(unit>0))return;
      w=box.width/unit;h=box.height/unit;
    }
    const x=(W-w)/2,y=(H-h)/2;
    attr(svg,"viewBox",[x,y,w,h].join(" "));
    attr(svg,"width",w);attr(svg,"height",h);
    for(const [rect,top,height] of [[back,y,h],[plotClip,y+76,h-204]]){
      attr(rect,"x",x);attr(rect,"y",top);attr(rect,"width",w);attr(rect,"height",height);
    }
    attr(heading,"transform","translate("+x+" "+y+")");attr(count,"x",w-235);
    attr(footer,"transform","translate("+x+" "+(-y)+")");attr(rule,"x2",w-24);
  }
  function applySize(){
    shell.classList.toggle("manual-size",!!networkSize);
    if(networkSize){
      shell.style.setProperty("--map-width",networkSize.w+"px");
      shell.style.setProperty("--map-height",networkSize.h+"px");
    }else{
      shell.style.removeProperty("--map-width");shell.style.removeProperty("--map-height");
    }
    fitFrame();
  }
  function resize(w,h){
    const available=view.clientWidth;
    networkSize={unit:networkSize?.unit||svg.getScreenCTM().a,
      w:Math.min(available,Math.max(480,w)), h:Math.max(240,Math.min(innerHeight,h))};
    applySize();
  }
  button(toolsRow,"Reset size",()=>{networkSize=null;applySize();});
  const grip=elem("button","⤡",shell);grip.type="button";grip.className="map-grip";
  grip.title="Resize map: drag or use arrow keys";grip.setAttribute("aria-label",grip.title);
  let sizing=null;
  grip.onpointerdown=e=>{
    if(e.button!==0||sizing)return;
    sizing={id:e.pointerId,x:e.clientX,y:e.clientY,w:shell.offsetWidth,h:svg.getBoundingClientRect().height};
    grip.setPointerCapture(e.pointerId);
  };
  grip.onpointermove=e=>{if(sizing?.id===e.pointerId)resize(sizing.w+e.clientX-sizing.x,sizing.h+e.clientY-sizing.y);};
  grip.onpointerup=grip.onpointercancel=grip.onlostpointercapture=()=>{sizing=null;};
  grip.onkeydown=e=>{
    const delta={ArrowLeft:[-32,0],ArrowRight:[32,0],ArrowUp:[0,-32],ArrowDown:[0,32]}[e.key];
    if(delta){e.preventDefault();resize(shell.offsetWidth+delta[0],svg.getBoundingClientRect().height+delta[1]);}
  };
  applySize();
  networkSizeObserver=new ResizeObserver(()=>{if(networkSize)fitFrame();});
  networkSizeObserver.observe(svg);
  button(toolsRow,"Save SVG",()=>{const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)],{type:"image/svg+xml"}));
    const a=elem("a","",null);a.href=url;a.download="research-network.svg";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  elem("p","Select a node for its paper and neighbors, or an edge for evidence. Scroll to zoom; drag the background or nodes to move.",view).className="map-foot";
  listMatches();paint();
}
