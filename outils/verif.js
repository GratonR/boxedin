/* Vérifie, depuis un onglet ouvert sur le site d'annonces, si les liens déjà publiés sont encore en ligne.
   Coller ce fichier dans l'onglet, puis : BI.lancer("bienici", 2000) ; relire BI.etat() toutes les 30 s jusqu'à fini:true.
   Dans le doute (blocage, captcha, erreur réseau, page inattendue) un lien n'est JAMAIS déclaré mort. */
window.BI=(()=>{
  const SITES={
    bienici:{hote:"bienici.com",par:4,pause:150,faux:"https://www.bienici.com/annonce/location/paris-15e/appartement/2pieces/zz-inexistante-000000001"},
    pap:{hote:"pap.fr",par:1,pause:2500,faux:"https://www.pap.fr/annonces/appartement-paris-15e-75015-r999999999"},
    seloger:{hote:"seloger.com",par:1,pause:1500,faux:"https://www.seloger.com/annonce/location/ile-de-france/paris-75/paris-75000/26ZZZZZZZZZZ"},
  };
  const DATA="https://gratonr.github.io/boxedin/data/listings.json";
  const attendre=ms=>new Promise(r=>setTimeout(r,ms*(.7+Math.random()*.6)));
  const surHote=(u,h)=>{try{const x=new URL(u).hostname;return x===h||x==="www."+h}catch(e){return false}};
  let S={fini:false};
  // Renvoie "vivante", "morte", "doute" ou "bloque"
  async function lire(site,url){
    let r;
    try{
      if(site==="bienici"){
        const id=decodeURIComponent(new URL(url).pathname.split("/").pop());
        r=await fetch("/realEstateAd.json?id="+encodeURIComponent(id));
        if([401,403,429].includes(r.status))return "bloque";
        if([404,410].includes(r.status))return "morte";
        if(!r.ok)return "doute";
        const t=await r.text();let j;try{j=JSON.parse(t)}catch(e){return "doute"}
        if(j&&j.id===id)return j.status&&j.status.onTheMarket===false?"morte":"vivante";
        return "doute";
      }
      const p=new URL(url).pathname;
      r=await fetch(p,{credentials:"include"});
      if([401,403,429,503].includes(r.status))return "bloque";
      if([404,410].includes(r.status))return "morte";
      if(!r.ok)return "doute";
      const t=await r.text();
      if(/captcha-delivery|cf-chl|challenge-platform\/h|Just a moment/i.test(t)&&t.length<60000)return "bloque";
      const txt=new DOMParser().parseFromString(t,"text/html");txt.querySelectorAll("script,style,noscript").forEach(e=>e.remove());
      const corps=(txt.body?txt.body.textContent:"").replace(/\s+/g," ");
      if(/(annonce|bien)[^.]{0,60}(n['’]est plus (disponible|en ligne)|n['’]existe plus|a été (supprimée|retirée|désactivée)|a expiré|est expirée)/i.test(corps))return "morte";
      const ref=p.split("/").filter(Boolean).pop().split("-").pop();
      if(r.redirected&&!r.url.includes(ref))return "morte";
      return /€/.test(corps)&&r.url.includes(ref)?"vivante":"doute";
    }catch(e){return "doute"}
  }
  // Étalonnage : une annonce relevée à l'instant dans la recherche doit être "vivante", une adresse inventée doit être "morte".
  async function etalonner(site,vivantes){
    const a=[];for(const u of vivantes.slice(0,3)){a.push(await lire(site,u));await attendre(SITES[site].pause)}
    const f=await lire(site,SITES[site].faux);
    return {vivantes:a,fausse:f,ok:a.length>0&&a.every(x=>x==="vivante")&&f==="morte"};
  }
  async function lancer(site,max,vivantes){
    const c=SITES[site];S={site,fini:false,mortes:[],vivantes:0,doutes:[],bloque:false,traites:0};
    S.etalon=await etalonner(site,vivantes||[]);
    if(!S.etalon.ok){S.fini=true;S.raison="étalonnage raté : ne rien retirer pour ce site";return}
    let d;try{d=await fetch(DATA,{cache:"no-store"}).then(r=>r.json())}catch(e){S.fini=true;S.raison="fichier d'annonces illisible depuis cet onglet";return}
    S.majFichier=d.updatedAt;
    const vieux=Date.now()-3*864e5,V=l=>(l.verif&&l.verif[site])||l.createdAt||0;
    const file=d.listings.filter(l=>V(l)<vieux).sort((a,b)=>V(a)-V(b)||(a.id<b.id?-1:1)).flatMap(l=>l.urls.filter(u=>surHote(u,c.hote)).map(u=>[l.id,u])).slice(0,max);
    S.total=file.length;S.vues=[];let i=0,suite=0;
    await Promise.all(Array.from({length:c.par},async()=>{
      while(i<file.length&&!S.bloque){
        const [id,u]=file[i++];const v=await lire(site,u);
        if(v==="bloque"){S.bloque=true;break}
        S.traites++;
        if(v==="doute"){S.doutes.push(id);if(++suite>=15){S.bloque=true;break}}
        else{suite=0;if(v==="morte")S.mortes.push(u);else S.vivantes++,S.vues.push(id)}
        await attendre(c.pause);
      }}));
    S.fini=true;
  }
  return {lancer:(s,m,v)=>{lancer(s,m,v).catch(e=>{S.fini=true;S.raison=String(e)});return "lancé"},
    etat:()=>JSON.stringify({...S,mortes:S.mortes&&S.mortes.length,vues:undefined,doutes:S.doutes&&S.doutes.length}),
    // Résultat compact, par tranches si besoin : BI.resultat(0,400)
    resultat:(a=0,b=1e9)=>JSON.stringify({site:S.site,mortes:(S.mortes||[]).slice(a,b),vues:(S.vues||[]).slice(a,b).join(" ")})};
})();
"BI prêt"
