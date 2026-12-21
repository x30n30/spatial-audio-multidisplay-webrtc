(()=>{
 const button=document.createElement('button');
 button.id='theme';button.type='button';
 document.querySelector('header').append(button);
 const key='aau930-theme';
 function apply(mode){
  document.documentElement.dataset.theme=mode;
  button.textContent=mode==='dark'?'☀ Light mode':'☾ Dark mode';
 }
 let initial='light';
 try{initial=localStorage.getItem(key)||initial}catch{}
 apply(initial);
 button.onclick=()=>{
  const mode=document.documentElement.dataset.theme==='dark'?'light':'dark';
  apply(mode);
  try{localStorage.setItem(key,mode)}catch{}
 };
 window.addEventListener('storage',e=>{if(e.key===key)apply(e.newValue||'light')});
})();
