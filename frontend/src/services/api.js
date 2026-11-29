export async function api(path, options={}){const r=await fetch('/api'+path,{...options,headers:{'Content-Type':'application/json',...(options.headers||{})}}); let data; try{data=await r.json()}catch{data={error:'Unexpected server response.'}} if(!r.ok) throw new Error(data.error||'Request failed'); return data}
export const send=(method,body)=>({method,body:JSON.stringify(body)});
