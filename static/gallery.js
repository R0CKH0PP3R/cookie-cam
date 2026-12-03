const gallery=document.getElementById('gallery'),count=document.getElementById('photo-count');
const viewer=document.getElementById('viewer'),viewerImage=document.getElementById('viewer-image'),caption=document.getElementById('viewer-caption');
const previousButton=document.getElementById('previous-photo'),nextButton=document.getElementById('next-photo');
let photos=[],selectedIndex=-1;

function updateViewer(){
  if(selectedIndex<0||selectedIndex>=photos.length)return;
  const p=photos[selectedIndex];
  viewerImage.src=p.url;
  caption.textContent=`${new Date(p.timestamp).toLocaleString()} · ${selectedIndex+1} of ${photos.length}`;
  previousButton.disabled=selectedIndex===0;
  nextButton.disabled=selectedIndex===photos.length-1;
}
function showPhoto(index){
  if(index<0||index>=photos.length)return;
  selectedIndex=index;
  updateViewer();
  viewer.hidden=false;
}
function closeViewer(){viewer.hidden=true;}
function movePhoto(direction){showPhoto(selectedIndex+direction);}

document.getElementById('close-viewer').onclick=closeViewer;
previousButton.onclick=e=>{e.stopPropagation();movePhoto(-1);};
nextButton.onclick=e=>{e.stopPropagation();movePhoto(1);};
viewer.addEventListener('click',e=>{if(e.target===viewer)closeViewer();});
document.addEventListener('keydown',e=>{
  if(viewer.hidden)return;
  if(e.key==='Escape')closeViewer();
  else if(e.key==='ArrowLeft')movePhoto(-1);
  else if(e.key==='ArrowRight')movePhoto(1);
});

async function load(){
 try{
  photos=await (await fetch('/api/photos')).json();
  count.textContent=photos.length+' photo'+(photos.length===1?'':'s');
  gallery.innerHTML='';
  if(!photos.length){gallery.innerHTML='<p class="hint">No photos yet. The gallery will fill up when motion is detected.</p>';return;}
  for(let i=0;i<photos.length;i++){
    const p=photos[i],card=document.createElement('article');card.className='photo';
    const img=document.createElement('img');img.src=p.url;img.loading='lazy';img.alt='Hamster captured by motion detection';
    const info=document.createElement('div');info.textContent=new Date(p.timestamp).toLocaleString();
    card.append(img,info);card.onclick=()=>showPhoto(i);gallery.append(card);
  }
  if(!viewer.hidden&&selectedIndex>=0){
    // Keep the selected photo selected if the list refreshes.
    const selectedName=viewerImage.src.split('/').pop();
    const newIndex=photos.findIndex(p=>p.name===selectedName);
    if(newIndex>=0){selectedIndex=newIndex;updateViewer();}
    else closeViewer();
  }
 }catch(e){count.textContent='Could not load photos.';}
}
load();setInterval(load,30000);
