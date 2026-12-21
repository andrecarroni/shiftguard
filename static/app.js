"use strict";
const $ = id => document.getElementById(id);
let result;
function element(tag,text,cls) {
  const e=document.createElement(tag); e.textContent=text;
  if(cls)e.className=cls; return e;
}
async function example(){
  const response=await fetch("/example");
  if(!response.ok)throw Error("Não foi possível carregar o exemplo.");
  $("editor").value=JSON.stringify(await response.json(),null,2);
}
function render(data){
  result=data;
  const {assigned,required,unfilled}=data.coverage;
  $("covered").textContent=assigned+"/"+required;
  $("gaps").textContent=unfilled;
  $("percent").textContent=Math.round(100*assigned/required)+"%";
  $("proof").textContent=(data.optimality_proven?"Ótimo dentro do modelo comprovado.":"Melhor solução encontrada dentro do limite de busca.")+" Nós explorados: "+data.nodes_visited;
  $("shifts").replaceChildren();
  for(const s of data.assignments){
    const row=element("div","","shift"), details=element("div","");
    details.append(element("strong",s.shift_id+" · "+s.skill),element("small",new Date(s.start).toLocaleString()+" → "+new Date(s.end).toLocaleString()),element("small",s.workers.join(", ")||"Sem profissional"));
    row.append(details,element("span",s.unfilled?s.unfilled+" vaga(s)":"Coberto",s.unfilled?"tag gap":"tag"));
    $("shifts").append(row);
  }
  $("loads").replaceChildren();
  for(const [id,minutes] of Object.entries(data.workload_minutes)){
    const row=element("div","","load");
    row.append(element("span",id),element("strong",(minutes/60).toFixed(1)+" h"));
    $("loads").append(row);
  }
  $("download").disabled=false;
}
$("load").addEventListener("click",()=>example().catch(e=>$("status").textContent=e.message));
$("file").addEventListener("change",async e=>{
  const file=e.target.files[0];if(!file)return;
  try{if(file.size>500000)throw Error("Arquivo acima de 500 KB.");$("editor").value=JSON.stringify(JSON.parse(await file.text()),null,2);$("status").textContent="Arquivo importado.";}
  catch(err){$("status").textContent=err.message;}
});
$("run").addEventListener("click",async()=>{
  $("run").disabled=true;$("status").textContent="Calculando…";
  try{
    const response=await fetch("/api/v1/plan",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(JSON.parse($("editor").value))});
    const data=await response.json();
    if(!response.ok)throw Error(JSON.stringify(data.detail||data));
    render(data);$("status").textContent="Plano gerado.";
  }catch(e){$("status").textContent=e.message;}
  finally{$("run").disabled=false;}
});
$("download").addEventListener("click",()=>{
  if(!result)return;const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="shiftguard-plan.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
example().catch(e=>$("status").textContent=e.message);
