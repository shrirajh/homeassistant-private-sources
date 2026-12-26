(function(){const e=document.createElement("link").relList;if(e&&e.supports&&e.supports("modulepreload"))return;for(const i of document.querySelectorAll('link[rel="modulepreload"]'))a(i);new MutationObserver(i=>{for(const n of i)if(n.type==="childList")for(const o of n.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&a(o)}).observe(document,{childList:!0,subtree:!0});function s(i){const n={};return i.integrity&&(n.integrity=i.integrity),i.referrerPolicy&&(n.referrerPolicy=i.referrerPolicy),i.crossOrigin==="use-credentials"?n.credentials="include":i.crossOrigin==="anonymous"?n.credentials="omit":n.credentials="same-origin",n}function a(i){if(i.ep)return;i.ep=!0;const n=s(i);fetch(i.href,n)}})();const X=globalThis,ot=X.ShadowRoot&&(X.ShadyCSS===void 0||X.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,lt=Symbol(),mt=new WeakMap;let Pt=class{constructor(e,s,a){if(this._$cssResult$=!0,a!==lt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=s}get styleSheet(){let e=this.o;const s=this.t;if(ot&&e===void 0){const a=s!==void 0&&s.length===1;a&&(e=mt.get(s)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),a&&mt.set(s,e))}return e}toString(){return this.cssText}};const Dt=t=>new Pt(typeof t=="string"?t:t+"",void 0,lt),dt=(t,...e)=>{const s=t.length===1?t[0]:e.reduce((a,i,n)=>a+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+t[n+1],t[0]);return new Pt(s,t,lt)},Nt=(t,e)=>{if(ot)t.adoptedStyleSheets=e.map(s=>s instanceof CSSStyleSheet?s:s.styleSheet);else for(const s of e){const a=document.createElement("style"),i=X.litNonce;i!==void 0&&a.setAttribute("nonce",i),a.textContent=s.cssText,t.appendChild(a)}},gt=ot?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let s="";for(const a of e.cssRules)s+=a.cssText;return Dt(s)})(t):t;const{is:Mt,defineProperty:It,getOwnPropertyDescriptor:Lt,getOwnPropertyNames:jt,getOwnPropertySymbols:Bt,getPrototypeOf:zt}=Object,st=globalThis,$t=st.trustedTypes,Ft=$t?$t.emptyScript:"",qt=st.reactiveElementPolyfillSupport,G=(t,e)=>t,tt={toAttribute(t,e){switch(e){case Boolean:t=t?Ft:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let s=t;switch(e){case Boolean:s=t!==null;break;case Number:s=t===null?null:Number(t);break;case Object:case Array:try{s=JSON.parse(t)}catch{s=null}}return s}},ct=(t,e)=>!Mt(t,e),bt={attribute:!0,type:String,converter:tt,reflect:!1,useDefault:!1,hasChanged:ct};Symbol.metadata??=Symbol("metadata"),st.litPropertyMetadata??=new WeakMap;let L=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,s=bt){if(s.state&&(s.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((s=Object.create(s)).wrapped=!0),this.elementProperties.set(e,s),!s.noAccessor){const a=Symbol(),i=this.getPropertyDescriptor(e,a,s);i!==void 0&&It(this.prototype,e,i)}}static getPropertyDescriptor(e,s,a){const{get:i,set:n}=Lt(this.prototype,e)??{get(){return this[s]},set(o){this[s]=o}};return{get:i,set(o){const u=i?.call(this);n?.call(this,o),this.requestUpdate(e,u,a)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??bt}static _$Ei(){if(this.hasOwnProperty(G("elementProperties")))return;const e=zt(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(G("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(G("properties"))){const s=this.properties,a=[...jt(s),...Bt(s)];for(const i of a)this.createProperty(i,s[i])}const e=this[Symbol.metadata];if(e!==null){const s=litPropertyMetadata.get(e);if(s!==void 0)for(const[a,i]of s)this.elementProperties.set(a,i)}this._$Eh=new Map;for(const[s,a]of this.elementProperties){const i=this._$Eu(s,a);i!==void 0&&this._$Eh.set(i,s)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){const s=[];if(Array.isArray(e)){const a=new Set(e.flat(1/0).reverse());for(const i of a)s.unshift(gt(i))}else e!==void 0&&s.push(gt(e));return s}static _$Eu(e,s){const a=s.attribute;return a===!1?void 0:typeof a=="string"?a:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){const e=new Map,s=this.constructor.elementProperties;for(const a of s.keys())this.hasOwnProperty(a)&&(e.set(a,this[a]),delete this[a]);e.size>0&&(this._$Ep=e)}createRenderRoot(){const e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Nt(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,s,a){this._$AK(e,a)}_$ET(e,s){const a=this.constructor.elementProperties.get(e),i=this.constructor._$Eu(e,a);if(i!==void 0&&a.reflect===!0){const n=(a.converter?.toAttribute!==void 0?a.converter:tt).toAttribute(s,a.type);this._$Em=e,n==null?this.removeAttribute(i):this.setAttribute(i,n),this._$Em=null}}_$AK(e,s){const a=this.constructor,i=a._$Eh.get(e);if(i!==void 0&&this._$Em!==i){const n=a.getPropertyOptions(i),o=typeof n.converter=="function"?{fromAttribute:n.converter}:n.converter?.fromAttribute!==void 0?n.converter:tt;this._$Em=i;const u=o.fromAttribute(s,n.type);this[i]=u??this._$Ej?.get(i)??u,this._$Em=null}}requestUpdate(e,s,a,i=!1,n){if(e!==void 0){const o=this.constructor;if(i===!1&&(n=this[e]),a??=o.getPropertyOptions(e),!((a.hasChanged??ct)(n,s)||a.useDefault&&a.reflect&&n===this._$Ej?.get(e)&&!this.hasAttribute(o._$Eu(e,a))))return;this.C(e,s,a)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,s,{useDefault:a,reflect:i,wrapped:n},o){a&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,o??s??this[e]),n!==!0||o!==void 0)||(this._$AL.has(e)||(this.hasUpdated||a||(s=void 0),this._$AL.set(e,s)),i===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(s){Promise.reject(s)}const e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[i,n]of this._$Ep)this[i]=n;this._$Ep=void 0}const a=this.constructor.elementProperties;if(a.size>0)for(const[i,n]of a){const{wrapped:o}=n,u=this[i];o!==!0||this._$AL.has(i)||u===void 0||this.C(i,void 0,n,u)}}let e=!1;const s=this._$AL;try{e=this.shouldUpdate(s),e?(this.willUpdate(s),this._$EO?.forEach(a=>a.hostUpdate?.()),this.update(s)):this._$EM()}catch(a){throw e=!1,this._$EM(),a}e&&this._$AE(s)}willUpdate(e){}_$AE(e){this._$EO?.forEach(s=>s.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(s=>this._$ET(s,this[s])),this._$EM()}updated(e){}firstUpdated(e){}};L.elementStyles=[],L.shadowRootOptions={mode:"open"},L[G("elementProperties")]=new Map,L[G("finalized")]=new Map,qt?.({ReactiveElement:L}),(st.reactiveElementVersions??=[]).push("2.1.2");const ht=globalThis,vt=t=>t,et=ht.trustedTypes,ft=et?et.createPolicy("lit-html",{createHTML:t=>t}):void 0,Tt="$lit$",O=`lit$${Math.random().toFixed(9).slice(2)}$`,Ot="?"+O,Vt=`<${Ot}>`,M=document,K=()=>M.createComment(""),Y=t=>t===null||typeof t!="object"&&typeof t!="function",pt=Array.isArray,Wt=t=>pt(t)||typeof t?.[Symbol.iterator]=="function",at=`[ 	
\f\r]`,W=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,yt=/-->/g,wt=/>/g,D=RegExp(`>|${at}(?:([^\\s"'>=/]+)(${at}*=${at}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),_t=/'/g,kt=/"/g,Rt=/^(?:script|style|textarea|title)$/i,Gt=t=>(e,...s)=>({_$litType$:t,strings:e,values:s}),r=Gt(1),x=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),xt=new WeakMap,N=M.createTreeWalker(M,129);function Ht(t,e){if(!pt(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return ft!==void 0?ft.createHTML(e):e}const Kt=(t,e)=>{const s=t.length-1,a=[];let i,n=e===2?"<svg>":e===3?"<math>":"",o=W;for(let u=0;u<s;u++){const c=t[u];let $,v,m=-1,C=0;for(;C<c.length&&(o.lastIndex=C,v=o.exec(c),v!==null);)C=o.lastIndex,o===W?v[1]==="!--"?o=yt:v[1]!==void 0?o=wt:v[2]!==void 0?(Rt.test(v[2])&&(i=RegExp("</"+v[2],"g")),o=D):v[3]!==void 0&&(o=D):o===D?v[0]===">"?(o=i??W,m=-1):v[1]===void 0?m=-2:(m=o.lastIndex-v[2].length,$=v[1],o=v[3]===void 0?D:v[3]==='"'?kt:_t):o===kt||o===_t?o=D:o===yt||o===wt?o=W:(o=D,i=void 0);const P=o===D&&t[u+1].startsWith("/>")?" ":"";n+=o===W?c+Vt:m>=0?(a.push($),c.slice(0,m)+Tt+c.slice(m)+O+P):c+O+(m===-2?u:P)}return[Ht(t,n+(t[s]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),a]};class J{constructor({strings:e,_$litType$:s},a){let i;this.parts=[];let n=0,o=0;const u=e.length-1,c=this.parts,[$,v]=Kt(e,s);if(this.el=J.createElement($,a),N.currentNode=this.el.content,s===2||s===3){const m=this.el.content.firstChild;m.replaceWith(...m.childNodes)}for(;(i=N.nextNode())!==null&&c.length<u;){if(i.nodeType===1){if(i.hasAttributes())for(const m of i.getAttributeNames())if(m.endsWith(Tt)){const C=v[o++],P=i.getAttribute(m).split(O),Q=/([.?@])?(.*)/.exec(C);c.push({type:1,index:n,name:Q[2],strings:P,ctor:Q[1]==="."?Jt:Q[1]==="?"?Zt:Q[1]==="@"?Qt:it}),i.removeAttribute(m)}else m.startsWith(O)&&(c.push({type:6,index:n}),i.removeAttribute(m));if(Rt.test(i.tagName)){const m=i.textContent.split(O),C=m.length-1;if(C>0){i.textContent=et?et.emptyScript:"";for(let P=0;P<C;P++)i.append(m[P],K()),N.nextNode(),c.push({type:2,index:++n});i.append(m[C],K())}}}else if(i.nodeType===8)if(i.data===Ot)c.push({type:2,index:n});else{let m=-1;for(;(m=i.data.indexOf(O,m+1))!==-1;)c.push({type:7,index:n}),m+=O.length-1}n++}}static createElement(e,s){const a=M.createElement("template");return a.innerHTML=e,a}}function j(t,e,s=t,a){if(e===x)return e;let i=a!==void 0?s._$Co?.[a]:s._$Cl;const n=Y(e)?void 0:e._$litDirective$;return i?.constructor!==n&&(i?._$AO?.(!1),n===void 0?i=void 0:(i=new n(t),i._$AT(t,s,a)),a!==void 0?(s._$Co??=[])[a]=i:s._$Cl=i),i!==void 0&&(e=j(t,i._$AS(t,e.values),i,a)),e}class Yt{constructor(e,s){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=s}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){const{el:{content:s},parts:a}=this._$AD,i=(e?.creationScope??M).importNode(s,!0);N.currentNode=i;let n=N.nextNode(),o=0,u=0,c=a[0];for(;c!==void 0;){if(o===c.index){let $;c.type===2?$=new Z(n,n.nextSibling,this,e):c.type===1?$=new c.ctor(n,c.name,c.strings,this,e):c.type===6&&($=new Xt(n,this,e)),this._$AV.push($),c=a[++u]}o!==c?.index&&(n=N.nextNode(),o++)}return N.currentNode=M,i}p(e){let s=0;for(const a of this._$AV)a!==void 0&&(a.strings!==void 0?(a._$AI(e,a,s),s+=a.strings.length-2):a._$AI(e[s])),s++}}class Z{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,s,a,i){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=e,this._$AB=s,this._$AM=a,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode;const s=this._$AM;return s!==void 0&&e?.nodeType===11&&(e=s.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,s=this){e=j(this,e,s),Y(e)?e===l||e==null||e===""?(this._$AH!==l&&this._$AR(),this._$AH=l):e!==this._$AH&&e!==x&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Wt(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==l&&Y(this._$AH)?this._$AA.nextSibling.data=e:this.T(M.createTextNode(e)),this._$AH=e}$(e){const{values:s,_$litType$:a}=e,i=typeof a=="number"?this._$AC(e):(a.el===void 0&&(a.el=J.createElement(Ht(a.h,a.h[0]),this.options)),a);if(this._$AH?._$AD===i)this._$AH.p(s);else{const n=new Yt(i,this),o=n.u(this.options);n.p(s),this.T(o),this._$AH=n}}_$AC(e){let s=xt.get(e.strings);return s===void 0&&xt.set(e.strings,s=new J(e)),s}k(e){pt(this._$AH)||(this._$AH=[],this._$AR());const s=this._$AH;let a,i=0;for(const n of e)i===s.length?s.push(a=new Z(this.O(K()),this.O(K()),this,this.options)):a=s[i],a._$AI(n),i++;i<s.length&&(this._$AR(a&&a._$AB.nextSibling,i),s.length=i)}_$AR(e=this._$AA.nextSibling,s){for(this._$AP?.(!1,!0,s);e!==this._$AB;){const a=vt(e).nextSibling;vt(e).remove(),e=a}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}}class it{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,s,a,i,n){this.type=1,this._$AH=l,this._$AN=void 0,this.element=e,this.name=s,this._$AM=i,this.options=n,a.length>2||a[0]!==""||a[1]!==""?(this._$AH=Array(a.length-1).fill(new String),this.strings=a):this._$AH=l}_$AI(e,s=this,a,i){const n=this.strings;let o=!1;if(n===void 0)e=j(this,e,s,0),o=!Y(e)||e!==this._$AH&&e!==x,o&&(this._$AH=e);else{const u=e;let c,$;for(e=n[0],c=0;c<n.length-1;c++)$=j(this,u[a+c],s,c),$===x&&($=this._$AH[c]),o||=!Y($)||$!==this._$AH[c],$===l?e=l:e!==l&&(e+=($??"")+n[c+1]),this._$AH[c]=$}o&&!i&&this.j(e)}j(e){e===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}}class Jt extends it{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===l?void 0:e}}class Zt extends it{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==l)}}class Qt extends it{constructor(e,s,a,i,n){super(e,s,a,i,n),this.type=5}_$AI(e,s=this){if((e=j(this,e,s,0)??l)===x)return;const a=this._$AH,i=e===l&&a!==l||e.capture!==a.capture||e.once!==a.once||e.passive!==a.passive,n=e!==l&&(a===l||i);i&&this.element.removeEventListener(this.name,this,a),n&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}}class Xt{constructor(e,s,a){this.element=e,this.type=6,this._$AN=void 0,this._$AM=s,this.options=a}get _$AU(){return this._$AM._$AU}_$AI(e){j(this,e)}}const te=ht.litHtmlPolyfillSupport;te?.(J,Z),(ht.litHtmlVersions??=[]).push("3.3.3");const ee=(t,e,s)=>{const a=s?.renderBefore??e;let i=a._$litPart$;if(i===void 0){const n=s?.renderBefore??null;a._$litPart$=i=new Z(e.insertBefore(K(),n),n,void 0,s??{})}return i._$AI(t),i};const ut=globalThis;let A=class extends L{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){const s=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=ee(s,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return x}};A._$litElement$=!0,A.finalized=!0,ut.litElementHydrateSupport?.({LitElement:A});const se=ut.litElementPolyfillSupport;se?.({LitElement:A});(ut.litElementVersions??=[]).push("4.2.2");const B=t=>(e,s)=>{s!==void 0?s.addInitializer(()=>{customElements.define(t,e)}):customElements.define(t,e)};const ie={attribute:!0,type:String,converter:tt,reflect:!1,hasChanged:ct},ae=(t=ie,e,s)=>{const{kind:a,metadata:i}=s;let n=globalThis.litPropertyMetadata.get(i);if(n===void 0&&globalThis.litPropertyMetadata.set(i,n=new Map),a==="setter"&&((t=Object.create(t)).wrapped=!0),n.set(s.name,t),a==="accessor"){const{name:o}=s;return{set(u){const c=e.get.call(this);e.set.call(this,u),this.requestUpdate(o,c,t,!0,u)},init(u){return u!==void 0&&this.C(o,void 0,t,u),u}}}if(a==="setter"){const{name:o}=s;return function(u){const c=this[o];e.call(this,u),this.requestUpdate(o,c,t,!0,u)}}throw Error("Unsupported decorator location: "+a)};function _(t){return(e,s)=>typeof s=="object"?ae(t,e,s):((a,i,n)=>{const o=i.hasOwnProperty(n);return i.constructor.createProperty(n,a),o?Object.getOwnPropertyDescriptor(i,n):void 0})(t,e,s)}function p(t){return _({...t,state:!0,attribute:!1})}class y extends Error{constructor(e,s,a,i){super(a),this.status=e,this.code=s,this.detail=i,this.name="ApiError"}}async function h(t,e="GET",s){const a=await fetch(t,{method:e,headers:{"Content-Type":"application/json"},body:s===void 0?void 0:JSON.stringify(s)}),i=await a.text();let n={};if(i)try{n=JSON.parse(i)}catch{n={error:i.slice(0,200)}}if(!a.ok)throw new y(a.status,String(n.code??"Error"),String(n.error??a.statusText),n.detail?String(n.detail):void 0);return n}const d={info:()=>h("api/info"),theme:t=>h(`api/theme?dark=${t?1:0}`),vault:{status:()=>h("api/vault"),setPassphrase:t=>h("api/vault/passphrase","POST",{passphrase:t}),change:(t,e)=>h("api/vault/passphrase","PUT",{current:t,new:e}),remove:t=>h("api/vault/passphrase","DELETE",{passphrase:t}),unlock:t=>h("api/vault/unlock","POST",{passphrase:t}),lock:()=>h("api/vault/lock","POST")},credentials:{list:()=>h("api/credentials"),create:t=>h("api/credentials","POST",t),remove:t=>h(`api/credentials/${t}`,"DELETE"),rotate:t=>h(`api/credentials/${t}/rotate`,"POST"),setTier:(t,e)=>h(`api/credentials/${t}/tier`,"PUT",{tier:e}),test:(t,e)=>h(`api/credentials/${t}/test`,"POST",{url:e})},repos:{list:()=>h("api/repos"),add:t=>h("api/repos","POST",t),patch:(t,e)=>h(`api/repos/${t}`,"PATCH",e),remove:(t,e=!1)=>h(`api/repos/${t}?force=${e?1:0}`,"DELETE"),refs:t=>h(`api/repos/${t}/refs`),releases:t=>h(`api/repos/${t}/releases`),refresh:t=>h(`api/repos/${t}/refresh`,"POST"),install:(t,e,s)=>h(`api/repos/${t}/install`,"POST",{ref:e,access:s}),review:(t,e)=>h(`api/repos/${t}/review${e?`?ref=${encodeURIComponent(e)}`:""}`),process:t=>h(`api/repos/${t}/process`),setAccess:(t,e)=>h(`api/repos/${t}/access`,"PUT",e),setMachine:(t,e)=>h(`api/repos/${t}/machine`,"PUT",{machine:e}),uninstall:(t,e=!1)=>h(`api/repos/${t}/uninstall`,"POST",{force:e}),addException:(t,e,s)=>h(`api/repos/${t}/age-exceptions`,"POST",{sha:e,note:s}),removeException:(t,e)=>h(`api/repos/${t}/age-exceptions/${e}`,"DELETE")},access:()=>h("api/access"),machines:{list:()=>h("api/machines"),pair:t=>h("api/machines","POST",t),forget:t=>h(`api/machines/${encodeURIComponent(t)}`,"DELETE")},hacs:{list:()=>h("api/hacs"),takeOver:t=>h(`api/hacs/${encodeURIComponent(t)}/take-over`,"POST")},certificates:{list:()=>h("api/certificates"),add:t=>h("api/certificates","POST",{pem:t}),remove:t=>h(`api/certificates/${t}`,"DELETE")},hosts:{scan:(t,e=22)=>h("api/hosts/scan","POST",{host:t,port:e}),trust:t=>h("api/hosts/trust","POST",{lines:t})},updates:{check:()=>h("api/updates/check","POST")},core:{restart:()=>h("api/core/restart","POST")},helper:{status:()=>h("api/helper"),install:()=>h("api/helper/install","POST")}},z=dt`
  :host {
    --psm-bg: var(--primary-background-color, #fafafa);
    --psm-card: var(--card-background-color, #ffffff);
    --psm-fg: var(--primary-text-color, #212121);
    --psm-muted: var(--secondary-text-color, #727272);
    --psm-line: var(--divider-color, rgba(0, 0, 0, 0.12));
    --psm-accent: var(--primary-color, #03a9f4);
    --psm-ok: var(--success-color, #43a047);
    --psm-warn: var(--warning-color, #ffa600);
    --psm-bad: var(--error-color, #db4437);
    --psm-radius: 12px;
  }

  @media (prefers-color-scheme: dark) {
    :host {
      --psm-bg: var(--primary-background-color, #111111);
      --psm-card: var(--card-background-color, #1c1c1c);
      --psm-fg: var(--primary-text-color, #e1e1e1);
      --psm-muted: var(--secondary-text-color, #9b9b9b);
      --psm-line: var(--divider-color, rgba(225, 225, 225, 0.12));
    }
  }
`,F=dt`
  * {
    box-sizing: border-box;
  }

  .card {
    background: var(--psm-card);
    border: 1px solid var(--psm-line);
    border-radius: var(--psm-radius);
    padding: 16px 20px;
    margin-bottom: 12px;
  }

  h2 {
    margin: 0 0 4px;
    font-size: 18px;
    font-weight: 600;
  }

  h3 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
  }

  .hint {
    color: var(--psm-muted);
    font-size: 13px;
  }
  p.hint {
    margin: 0 0 16px;
  }

  button {
    font: inherit;
    font-size: 13px;
    padding: 7px 14px;
    border-radius: 8px;
    border: 1px solid var(--psm-line);
    background: transparent;
    color: var(--psm-fg);
    cursor: pointer;
    transition: background 120ms ease, border-color 120ms ease;
  }
  button:hover:not(:disabled) {
    border-color: var(--psm-accent);
  }
  button:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }
  button.primary {
    background: var(--psm-accent);
    border-color: var(--psm-accent);
    color: #fff;
  }
  button.danger {
    color: var(--psm-bad);
    border-color: color-mix(in srgb, var(--psm-bad) 40%, transparent);
  }
  button.danger:hover:not(:disabled) {
    border-color: var(--psm-bad);
  }

  input,
  select,
  textarea {
    font: inherit;
    font-size: 13px;
    width: 100%;
    padding: 8px 10px;
    border-radius: 8px;
    border: 1px solid var(--psm-line);
    background: var(--psm-bg);
    color: var(--psm-fg);
  }
  input:focus,
  select:focus,
  textarea:focus {
    outline: 2px solid color-mix(in srgb, var(--psm-accent) 45%, transparent);
    outline-offset: -1px;
  }
  textarea {
    min-height: 110px;
    font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
    resize: vertical;
  }

  label {
    display: block;
    margin-bottom: 12px;
    font-size: 12px;
    color: var(--psm-muted);
  }
  label > span {
    display: block;
    margin-bottom: 5px;
  }
  label.inline {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    color: var(--psm-fg);
  }
  label.inline input {
    width: auto;
  }

  .row {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
  }
  .grow {
    flex: 1 1 150px;
    min-width: 0;
  }
  .actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 12px;
  }
  .grid2 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 0 16px;
  }

  .pill {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }
  .pill.ok {
    background: color-mix(in srgb, var(--psm-ok) 18%, transparent);
    color: var(--psm-ok);
  }
  .pill.warn {
    background: color-mix(in srgb, var(--psm-warn) 20%, transparent);
    color: var(--psm-warn);
  }
  .pill.bad {
    background: color-mix(in srgb, var(--psm-bad) 18%, transparent);
    color: var(--psm-bad);
  }
  .pill.plain {
    background: color-mix(in srgb, var(--psm-muted) 16%, transparent);
    color: var(--psm-muted);
  }

  code,
  .mono {
    font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
    font-size: 12px;
    word-break: break-all;
  }

  .banner {
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 13px;
    margin-bottom: 12px;
  }
  .banner.bad {
    background: color-mix(in srgb, var(--psm-bad) 12%, transparent);
    color: var(--psm-bad);
  }
  .banner.ok {
    background: color-mix(in srgb, var(--psm-ok) 12%, transparent);
    color: var(--psm-ok);
  }
  .banner.warn {
    background: color-mix(in srgb, var(--psm-warn) 14%, transparent);
    color: var(--psm-warn);
  }

  .empty {
    text-align: center;
    color: var(--psm-muted);
    padding: 36px 12px;
    font-size: 14px;
  }

  dl {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: 4px 14px;
    margin: 0;
    font-size: 13px;
  }
  dt {
    color: var(--psm-muted);
  }
  dd {
    margin: 0;
    overflow-wrap: anywhere;
  }

  h4 {
    margin: 18px 0 6px;
    font-size: 14px;
    font-weight: 600;
  }
  button.small {
    padding: 2px 9px;
    font-size: 12px;
  }
  .scroll {
    max-height: 280px;
    overflow: auto;
  }
  table.list {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  table.list th {
    text-align: left;
    font-weight: 600;
    color: var(--psm-muted);
    padding: 4px 10px 4px 0;
    border-bottom: 1px solid var(--psm-line);
  }
  table.list td {
    padding: 5px 10px 5px 0;
    border-bottom: 1px solid var(--psm-line);
    vertical-align: middle;
  }
`;var ne=Object.defineProperty,re=Object.getOwnPropertyDescriptor,E=(t,e,s,a)=>{for(var i=a>1?void 0:a?re(e,s):e,n=t.length-1,o;n>=0;n--)(o=t[n])&&(i=(a?o(e,s,i):o(i))||i);return a&&i&&ne(e,s,i),i};let w=class extends A{constructor(){super(...arguments),this.items=[],this.busy=!1,this.error="",this.notice="",this.adding=!1,this.kind="ssh",this.importing=!1,this.copied=""}connectedCallback(){super.connectedCallback(),this.load()}async load(){try{this.items=await d.credentials.list()}catch(t){this.error=t instanceof y?t.message:String(t)}}render(){return r`
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Credentials</h2>
            <p class="hint" style="margin:0">
              One credential per repository keeps the blast radius of a leak to a single repository.
            </p>
          </div>
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add credential"}
          </button>
        </div>
      </div>

      ${this.adding?this.renderForm():l}
      ${this.items.length===0&&!this.adding?r`<div class="card"><div class="empty">No credentials yet.</div></div>`:this.items.map(t=>this.renderCredential(t))}
    `}renderForm(){return r`
      <div class="card">
        <h3>New credential</h3>
        <div class="actions" style="margin:12px 0">
          <button class=${this.kind==="ssh"?"primary":""} @click=${()=>this.kind="ssh"}>
            SSH deploy key
          </button>
          <button
            class=${this.kind==="token"?"primary":""}
            @click=${()=>this.kind="token"}
          >
            Access token
          </button>
        </div>

        <form @submit=${this.onCreate}>
          <div class="grid2">
            <label>
              <span>Label</span>
              <input name="label" required placeholder="my-private-card" />
            </label>
            <label>
              <span>Tier</span>
              <select name="tier">
                <option value="unattended">unattended, updates without you</option>
                <option value="protected" ?disabled=${!this.status.passphrase_set}>
                  protected, needs the passphrase
                </option>
              </select>
            </label>
          </div>

          ${this.kind==="ssh"?this.renderSshFields():this.renderTokenFields()}

          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">
              ${this.busy?"Working…":this.kind==="ssh"&&!this.importing?"Generate key":"Save"}
            </button>
          </div>
        </form>
      </div>
    `}renderSshFields(){return r`
      <label class="inline" style="margin-bottom:12px">
        <input
          type="checkbox"
          .checked=${this.importing}
          @change=${t=>this.importing=t.target.checked}
        />
        Paste an existing private key instead of generating one
      </label>
      ${this.importing?r`<label>
            <span>Private key, unencrypted OpenSSH or PEM</span>
            <textarea name="private_key" required placeholder="-----BEGIN OPENSSH PRIVATE KEY-----"></textarea>
          </label>`:r`<p class="hint">
            A fresh Ed25519 key is generated. Copy the public half into the repository's deploy keys.
          </p>`}
    `}renderTokenFields(){return r`
      <div class="grid2">
        <label>
          <span>Token</span>
          <input name="token" type="password" required placeholder="github_pat_… or glpat-…" />
        </label>
        <label>
          <span>Username, optional</span>
          <input name="username" placeholder="x-access-token" />
        </label>
      </div>
    `}renderCredential(t){const e=t.tier==="protected"&&!this.status.unlocked;return r`
      <div class="card">
        <div class="row">
          <h3 class="grow">${t.label}</h3>
          <span class="pill plain">${t.kind}</span>
          <span class="pill ${t.tier==="protected"?"warn":"plain"}">${t.tier}</span>
          ${e?r`<span class="pill bad">locked</span>`:l}
        </div>

        <dl style="margin-top:10px">
          ${t.fingerprint?r`<dt>Fingerprint</dt>
                <dd class="mono">${t.fingerprint}</dd>`:l}
          ${t.username?r`<dt>Username</dt><dd>${t.username}</dd>`:l}
          <dt>Used by</dt>
          <dd>${t.repo_count} ${t.repo_count===1?"repository":"repositories"}</dd>
        </dl>

        ${t.public_key?r`
              <label style="margin-top:12px">
                <span>Public key, paste this into the deploy keys of the repository</span>
                <textarea readonly style="min-height:72px">${t.public_key}</textarea>
              </label>
              <button @click=${()=>this.copy(t)}>
                ${this.copied===t.id?"Copied":"Copy public key"}
              </button>
            `:l}

        <div class="actions">
          ${t.kind==="ssh"?r`<button ?disabled=${this.busy||e} @click=${()=>this.rotate(t)}>
                Rotate key
              </button>`:l}
          <button
            ?disabled=${this.busy||!this.status.passphrase_set||!this.status.unlocked}
            @click=${()=>this.move(t)}
            title=${this.status.passphrase_set?"":"Set a passphrase first"}
          >
            Move to ${t.tier==="protected"?"unattended":"protected"}
          </button>
          <button class="danger" ?disabled=${this.busy||t.repo_count>0} @click=${()=>this.deleteCredential(t)}>
            Delete
          </button>
        </div>
      </div>
    `}async copy(t){try{await navigator.clipboard.writeText(t.public_key??""),this.copied=t.id,setTimeout(()=>this.copied="",2e3)}catch{this.error="Clipboard access was refused, select the text manually"}}async act(t,e){this.busy=!0,this.error="",this.notice="";try{await t(),this.notice=e,await this.load(),this.dispatchEvent(new CustomEvent("credentials-changed",{bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof y?s.message:String(s)}finally{this.busy=!1}}onCreate(t){t.preventDefault();const e=new FormData(t.target),s={kind:this.kind,label:String(e.get("label")??""),tier:String(e.get("tier")??"unattended")};if(this.kind==="ssh"&&this.importing&&(s.private_key=String(e.get("private_key")??"")),this.kind==="token"){s.token=String(e.get("token")??"");const a=String(e.get("username")??"").trim();a&&(s.username=a)}this.act(async()=>{await d.credentials.create(s),this.adding=!1},"Credential created")}rotate(t){this.act(()=>d.credentials.rotate(t.id),"New key generated, update the deploy key")}move(t){const e=t.tier==="protected"?"unattended":"protected";this.act(()=>d.credentials.setTier(t.id,e),`Moved to the ${e} tier`)}deleteCredential(t){this.act(()=>d.credentials.remove(t.id),"Credential deleted")}};w.styles=[z,F];E([_({attribute:!1})],w.prototype,"status",2);E([p()],w.prototype,"items",2);E([p()],w.prototype,"busy",2);E([p()],w.prototype,"error",2);E([p()],w.prototype,"notice",2);E([p()],w.prototype,"adding",2);E([p()],w.prototype,"kind",2);E([p()],w.prototype,"importing",2);E([p()],w.prototype,"copied",2);w=E([B("psm-credentials-view")],w);const I={ATTRIBUTE:1,PROPERTY:3,BOOLEAN_ATTRIBUTE:4},oe=t=>(...e)=>({_$litDirective$:t,values:e});class le{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,s,a){this._$Ct=e,this._$AM=s,this._$Ci=a}_$AS(e,s){return this.update(e,s)}update(e,s){return this.render(...s)}}const de=t=>t.strings===void 0,ce={},he=(t,e=ce)=>t._$AH=e;const Ut=oe(class extends le{constructor(t){if(super(t),t.type!==I.PROPERTY&&t.type!==I.ATTRIBUTE&&t.type!==I.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!de(t))throw Error("`live` bindings can only contain a single expression")}render(t){return t}update(t,[e]){if(e===x||e===l)return e;const s=t.element,a=t.name;if(t.type===I.PROPERTY){if(e===s[a])return x}else if(t.type===I.BOOLEAN_ATTRIBUTE){if(!!e===s.hasAttribute(a))return x}else if(t.type===I.ATTRIBUTE&&s.getAttribute(a)===e+"")return x;return he(t),e}});var pe=Object.defineProperty,ue=Object.getOwnPropertyDescriptor,U=(t,e,s,a)=>{for(var i=a>1?void 0:a?ue(e,s):e,n=t.length-1,o;n>=0;n--)(o=t[n])&&(i=(a?o(e,s,i):o(i))||i);return a&&i&&pe(e,s,i),i};const me=[["all","everything"],["listed","only what is listed"],["none","nothing"]],nt={permissions:[],devices:[],network:{internet:"all",lan:"all",hosts:[]}};function ge(t){if(!t)return"age unknown";const e=Math.floor((Date.now()-new Date(t).getTime())/864e5);return e<1?"uploaded today":e<60?e===1?"uploaded yesterday":`${e} days old`:e<730?`${Math.round(e/30.4)} months old`:`${Math.floor(e/365)} years old`}function At(t,e=!1){const s=(n,o,u=c=>c.name)=>o.length?r`<dt>${n}</dt>
          <dd>
            ${o.map(c=>r`<div title=${c.places.join(`
`)}>
                ${u(c)} <span class="hint">${c.places[0]??""}</span>
              </div>`)}
          </dd>`:l,a={web:"talks to web servers",other:"opens connections of its own",lan:"looks around in the home network",given:"an address that you enter",listens:"waits for connections from others"},i=!(t.changes.length+t.hosts.length+t.network.length+t.programs.length+t.unclear.length+t.uses.length+t.rights.length+t.packages.length+t.permissions.length+t.devices.length);return r`
    <dl>
      ${s(t.exact?"May":"Rights",t.rights)}
      ${e?s("Opens",[...t.permissions,...t.devices],n=>n.opens??n.name):l}
      ${s("Changes",t.changes)} ${s("Contacts",t.hosts)}
      ${s("Network",t.network,n=>a[n.name]??n.name)}
      ${s("Runs programs",t.programs,n=>n.name==="?"?"one named elsewhere":n.name)}
      ${s("Uses Home Assistant's",t.uses)}
      ${s("Could not be followed",t.unclear,n=>`it ${n.name}`)}
      ${t.packages.length?r`<dt>Brings along</dt>
            <dd>
              ${t.packages.map(n=>r`<div>
                  ${n.name} ${n.version??""}
                  <span class="hint">
                    ${n.problem??ge(n.uploaded)}${n.pinned?"":", version not pinned"}
                  </span>
                </div>`)}
            </dd>`:l}
    </dl>
    ${i?r`<p class="hint" style="margin:0">Nothing worth mentioning.</p>`:l}
  `}let S=class extends A{constructor(){super(...arguments),this.action="Save",this.busy=!1,this.draft=nt,this.more=!1}willUpdate(t){if(t.has("access")||t.has("review")&&!this.access){const e=this.access??this.review?.suggested??nt;this.draft={permissions:[...e.permissions??[]],devices:[...e.devices??[]],network:{...nt.network,...e.network}}}}render(){const{network:t}=this.draft,e=t.internet==="listed"||t.lan==="listed";return r`
      ${this.renderGroup("permissions","Beyond Home Assistant's ordinary functions")}
      ${this.renderGroup("devices","Devices on this machine")}
      <button type="button" class="small" @click=${()=>this.more=!this.more}>
        ${this.more?"Show less":"Show everything that can be allowed"}
      </button>

      <h4>Network</h4>
      <div class="grid2">
        ${this.renderReach("internet","On the internet it may reach")}
        ${this.renderReach("lan","In the home network it may reach")}
      </div>
      ${e?r`<label>
            <span>
              Hosts and address ranges, one per line: api.example.com, *.example.com, 192.168.1.0/24
            </span>
            <textarea
              rows="4"
              spellcheck="false"
              .value=${t.hosts.join(`
`)}
              @change=${s=>this.setHosts(s.target.value)}
            ></textarea>
          </label>`:l}
      <div class="actions">
        <button class="primary" ?disabled=${this.busy} @click=${this.done}>${this.action}</button>
        <slot></slot>
      </div>
    `}renderGroup(t,e){const s=new Map((this.review?.[t]??[]).map(i=>[i.name,i.places])),a=Object.keys(this.options[t]).filter(i=>this.more||s.has(i)||this.draft[t].includes(i));return a.length?r`
      <h4>${e}</h4>
      ${a.map(i=>r`<label class="inline" title=${(s.get(i)??[]).join(`
`)}>
          <input
            type="checkbox"
            .checked=${Ut(this.draft[t].includes(i))}
            @change=${n=>this.set(t,i,n.target.checked)}
          />
          <span style="margin:0">
            ${this.options[t][i]}
            ${s.has(i)?r`<span class="pill warn">wanted</span>
                  <span class="hint">${s.get(i)?.[0]??""}</span>`:l}
          </span>
        </label>`)}
    `:l}renderReach(t,e){return r`<label>
      <span>${e}</span>
      <select
        @change=${s=>{const a=s.target.value;this.draft={...this.draft,network:{...this.draft.network,[t]:a}}}}
      >
        ${me.map(([s,a])=>r`<option value=${s} ?selected=${this.draft.network[t]===s}>
            ${a}
          </option>`)}
      </select>
    </label>`}set(t,e,s){const a=this.draft[t].filter(i=>i!==e);this.draft={...this.draft,[t]:s?[...a,e]:a}}setHosts(t){const e=t.split(/[\s,]+/).filter(Boolean);this.draft={...this.draft,network:{...this.draft.network,hosts:e}}}done(){this.dispatchEvent(new CustomEvent("access",{detail:this.draft}))}};S.styles=[z,F];U([_({attribute:!1})],S.prototype,"options",2);U([_({attribute:!1})],S.prototype,"review",2);U([_({attribute:!1})],S.prototype,"access",2);U([_()],S.prototype,"action",2);U([_({type:Boolean})],S.prototype,"busy",2);U([p()],S.prototype,"draft",2);U([p()],S.prototype,"more",2);S=U([B("psm-access")],S);var $e=Object.defineProperty,be=Object.getOwnPropertyDescriptor,b=(t,e,s,a)=>{for(var i=a>1?void 0:a?be(e,s):e,n=t.length-1,o;n>=0;n--)(o=t[n])&&(i=(a?o(e,s,i):o(i))||i);return a&&i&&$e(e,s,i),i};const ve=[["","detect automatically"],["integration","integration"],["plugin","Lovelace card"],["theme","theme"],["python_script","python script"],["appdaemon","AppDaemon app"],["addon","Home Assistant add-on"]],St=7;function fe(t){return t.ref_kind==="branch"?`rolling, branch ${t.pinned_ref??"default"}`:t.pinned?`pinned to ${t.pinned_label??t.pinned_ref}`:"newest tag"}function T(t){if(!t)return"unknown";const e=new Date(t);return Number.isNaN(e.getTime())?t:e.toLocaleString(void 0,{dateStyle:"medium",timeStyle:"short"})}function ye(t){return t==null?"not seen":t<1/24?"under an hour":t<2?`${Math.floor(t*24)} hours`:`${t.toFixed(1)} days`}function Et(t,e){return!!t.min_age_days&&e.eligible===!1&&!e.exempt}function Ct(t){const e=(t.replace(/^[vV]+/,"").match(/\d+/g)??[]).slice(0,4).map(Number);for(;e.length<4;)e.push(0);const s=/[-+._](alpha|beta|rc|dev|pre|snapshot)/i.test(t)?0:1;return[/^[vV]?\d/.test(t)?1:0,...e,s]}function rt(t,e){if(t.kind!==e.kind)return t.kind==="tag"?-1:1;if(t.kind==="tag"){const s=Ct(t.name),a=Ct(e.name);for(let i=0;i<s.length;i++)if(s[i]!==a[i])return a[i]-s[i];return e.name.localeCompare(t.name)}return(e.since??e.first_seen??"").localeCompare(t.since??t.first_seen??"")}let g=class extends A{constructor(){super(...arguments),this.credentials=[],this.items=[],this.busy="",this.error="",this.notice="",this.adding=!1,this.expanded="",this.refs={},this.exceptionDraft={},this.reviews={},this.processes={},this.machines=[],this.hacs=[]}connectedCallback(){super.connectedCallback(),this.load()}async load(){try{this.items=await d.repos.list(),this.options??=await d.access(),this.helper=await d.helper.status(),this.hacs=(await d.hacs.list()).repositories.filter(t=>t.supported&&!t.ours)}catch(t){this.error=t instanceof y?t.message:String(t)}}render(){const t=this.items.filter(e=>e.update_available).length;return r`
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Repositories</h2>
            <p class="hint" style="margin:0">
              ${this.items.length} tracked${t?`, ${t} with updates available`:""}
            </p>
          </div>
          <button ?disabled=${this.busy!==""} @click=${this.checkAll}>Check for updates</button>
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add repository"}
          </button>
        </div>
      </div>

      ${this.adding?this.renderAdd():l} ${this.hacs.length?this.renderHacs():l}
      ${this.items.length===0&&!this.adding?r`<div class="card"><div class="empty">Nothing tracked yet.</div></div>`:this.items.map(e=>this.renderRepo(e))}
    `}renderAdd(){return r`
      <div class="card">
        <h3>Add repository</h3>
        <p class="hint">
          Any git URL. Use an ssh URL with a deploy key, or an https URL with a token.
        </p>
        <form @submit=${this.onAdd}>
          <label>
            <span>Repository URL</span>
            <input name="url" required placeholder="git@github.com:me/my-private-card.git" />
          </label>
          <div class="grid2">
            <label>
              <span>Credential</span>
              <select name="credential_id">
                <option value="">none, public repository</option>
                ${this.credentials.map(t=>r`<option value=${t.id}>${t.label} (${t.kind}, ${t.tier})</option>`)}
              </select>
            </label>
            <label>
              <span>Category</span>
              <select name="category">
                ${ve.map(([t,e])=>r`<option value=${t}>${e}</option>`)}
              </select>
            </label>
            <label>
              <span>Release channel</span>
              <select name="ref_kind">
                <option value="tag">newest tag</option>
                <option value="branch">rolling, follow a branch</option>
              </select>
            </label>
            <label>
              <span>Branch or tag, optional</span>
              <input name="pinned_ref" placeholder="leave empty for newest tag or default branch" />
            </label>
          </div>
          <label class="inline" style="margin-bottom:12px">
            <input type="checkbox" name="auto_update" />
            Install updates automatically
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy!==""} type="submit">
              ${this.busy==="add"?"Cloning…":"Add"}
            </button>
          </div>
        </form>
      </div>
    `}renderHacs(){return r`
      <div class="card">
        <h3>Installed by HACS</h3>
        <p class="hint">
          Taking one over changes nothing about it: the same files at the same version stay where
          they are. From then on its updates come from here, with everything that goes with that,
          and HACS lets go of it.
        </p>
        <div class="scroll">
          <table class="list">
            ${this.hacs.map(t=>r`<tr>
                <td>${t.full_name} <span class="hint">${t.category}</span></td>
                <td>${t.version??""}</td>
                <td style="text-align:right">
                  <button class="small" ?disabled=${this.busy!==""} @click=${()=>this.takeOver([t])}>
                    Take over
                  </button>
                </td>
              </tr>`)}
          </table>
        </div>
        ${this.hacs.length>1?r`<div class="actions">
              <button ?disabled=${this.busy!==""} @click=${()=>this.takeOver(this.hacs)}>
                Take over all ${this.hacs.length}
              </button>
            </div>`:l}
      </div>
    `}renderAsking(t,e){const s=this.reviews[t.id];if(!s||!this.options)return r`<p class="hint" style="margin:14px 0 0">Reading its code…</p>`;const a=s.asks_for_more,i=s.sha===t.installed_ref,n=i?"Move it":t.installed?"Update":"Install",o=this.helper?.isolates,u=r`<button @click=${()=>this.asking=void 0}>Cancel</button>`;return r`
      <div style="margin-top:16px; border-top:1px solid var(--psm-line); padding-top:14px">
        <h3>
          ${i?"A process of its own for":t.installed?"Update to":"Install"}
          ${s.version}
        </h3>
        <p class="hint" style="margin:4px 0 10px">
          ${a.length?r`It asks for more than it has now: ${a.join("; ")}.`:"This is what its code was found to do."}
          ${o?"It runs in a process of its own, and gets only what is allowed here.":l}
        </p>
        ${o?l:r`<div class="banner warn">
              Nothing would hold it to this yet. It takes the current helper to run it in a process
              of its own, and without that it runs inside Home Assistant, where it can do anything.
              Install or update the helper on the Settings tab first.
            </div>`}
        ${o&&s.changes.length?this.renderChanges(t,s,e):l}
        ${At(s,!o)}
        ${o?r`<psm-access
              .options=${this.options}
              .review=${s}
              .access=${this.wanted(t,s)}
              ?busy=${this.busy!==""}
              action=${n}
              @access=${c=>this.installNow(t,e,c.detail)}
            >
              ${u}
            </psm-access>`:r`<div class="actions">
              <button ?disabled=${this.busy!==""} @click=${()=>this.installNow(t,e)}>
                ${n} all the same
              </button>
              ${u}
            </div>`}
      </div>
    `}renderChanges(t,e,s){return r`
      <div class="banner warn">
        It changes ${e.changes.map(a=>a.name).join(", ")} while it runs, which Home
        Assistant may use as well. In a process of its own it changes only its own copy. If it is
        there to guard or to alter Home Assistant, <b>it does nothing there</b>, even if it says that
        it is running. Inside Home Assistant it works, and nothing limits what it can do.
        <div class="actions">
          <button ?disabled=${this.busy!==""} @click=${()=>this.installInside(t,s)}>
            Run it inside Home Assistant
          </button>
        </div>
      </div>
    `}installInside(t,e){this.act(t.id,async()=>{await d.repos.patch(t.id,{isolated:!1});const s=await d.repos.install(t.id,e);return this.asking=void 0,s},s=>this.installed(t,s))}wanted(t,e){const s=t.access;if(!s)return e.suggested;const a=(i=[],n=[])=>[...new Set([...i,...n])];return{permissions:a(s.permissions,e.suggested.permissions),devices:a(s.devices,e.suggested.devices),network:{...s.network,hosts:a(s.network?.hosts,e.suggested.network.hosts)}}}renderRepo(t){const e=this.expanded===t.id,s=this.busy===t.id;return r`
      <div class="card">
        <div class="row">
          <div class="grow">
            <h3>${t.slug}</h3>
              <div class="hint" style="margin:2px 0 0">
              ${t.host} · ${t.category}
              ${t.ref_kind==="branch"?r`· <span class="pill plain">rolling</span>`:l}
              ${t.pinned?r`· <span class="pill plain">pinned</span>`:l}
              ${t.min_age_days?r`· <span class="pill plain">${t.min_age_days}-day minimum age</span>`:l}
            </div>
          </div>
          ${t.update_available?r`<span class="pill warn">
                ${t.pinned?`${t.available_version} available, pinned`:`update ${t.available_version}`}
              </span>`:l}
          <span class="pill ${t.installed?"ok":"plain"}">
            ${t.installed?t.installed_version??"installed":"not installed"}
          </span>
        </div>

        ${t.held_back?r`<p class="hint" style="margin:8px 0 0">
              ${t.held_back.version} is held back by the minimum release age until
              ${T(t.held_back.eligible_at)}.
            </p>`:l}
        ${t.last_error?r`<div class="banner bad" style="margin-top:10px">${t.last_error}</div>`:l}

        <div class="actions">
          <button
            class=${t.update_available&&!t.pinned||!t.installed?"primary":""}
            ?disabled=${s||this.asking?.id===t.id}
            title=${t.pinned?`Installs the pin, ${t.pinned_label??t.pinned_ref}`:""}
            @click=${()=>this.install(t)}
          >
            ${s?"Working…":t.installed?t.pinned?"Reinstall pin":"Update":"Install"}
          </button>
          <button ?disabled=${s} @click=${()=>this.refresh(t)}>Check</button>
          <button ?disabled=${s} @click=${()=>this.toggle(t)}>
            ${e?"Hide":"Details"}
          </button>
          ${t.installed?r`<button ?disabled=${s} @click=${()=>this.uninstall(t)}>Uninstall</button>`:l}
          <button class="danger" ?disabled=${s} @click=${()=>this.deleteRepo(t)}>Remove</button>
        </div>

        ${this.asking?.id===t.id?this.renderAsking(t,this.asking.ref):l}
        ${e?this.renderDetails(t):l}
      </div>
    `}renderProcess(t){const e=Object.entries(this.processes[t.id]??{});return r`
      <h4>Process</h4>
      <label class="inline">
        <input
          type="checkbox"
          .checked=${Ut(t.isolated)}
          @change=${s=>this.isolate(t,s.target.checked)}
        />
        Run it in a process of its own, where it cannot hold up or bring down Home Assistant
      </label>
      ${t.isolated&&!t.isolation_active&&t.installed?r`<p class="hint" style="margin:0 0 8px">
              It runs inside Home Assistant${t.isolation_note?`: ${t.isolation_note}`:""}.
            </p>
            ${this.helper?.isolates?r`<button
                  class="small"
                  ?disabled=${this.busy!==""}
                  @click=${()=>this.isolate(t,!0)}
                >
                  Move it to a process of its own
                </button>`:l}`:l}
      ${e.map(([s,a])=>r`
          <dl>
            <dt>${s}</dt>
            <dd>
              ${a.running?"running":"not running"}${a.machine?` on ${a.machine}`:""}${a.memory?`, ${Math.round(a.memory/1048576)} MB`:""}
            </dd>
            ${a.ended?r`<dt>Last ended</dt>
                  <dd>${T(new Date(a.ended.at*1e3).toISOString())}: ${a.ended.why}</dd>`:l}
            ${a.not_confined.length?r`<dt>Not confined</dt><dd>${a.not_confined.join("; ")}</dd>`:l}
          </dl>
          ${this.renderTurnedAway(t,a)}
        `)}
      ${t.isolation_active&&this.machines.length?r`<label style="margin-top:14px">
            <span>Runs on</span>
            <select
              @change=${s=>this.move(t,s.target.value||null)}
            >
              <option value="" ?selected=${!t.machine}>the machine that Home Assistant is on</option>
              ${this.machines.map(s=>r`<option value=${s.name} ?selected=${s.name===t.machine}>
                  ${s.name}${s.problem?" (does not answer)":""}
                </option>`)}
            </select>
          </label>`:l}
      ${t.isolation_active&&this.options?r`<psm-access
            .options=${this.options}
            .review=${this.reviews[t.id]}
            .access=${t.access}
            ?busy=${this.busy!==""}
            action="Save what it may do"
            @access=${s=>this.allow(t,s.detail)}
          ></psm-access>`:l}
    `}renderTurnedAway(t,e){const a=[...Object.entries(e.turned_away.names).map(([i])=>i),...e.turned_away.addresses];return a.length?r`
      <p class="hint" style="margin:10px 0 6px">It wanted to reach these, and was not let:</p>
      <div class="scroll">
        <table class="list">
          ${a.map(i=>r`<tr>
              <td class="mono">${i}</td>
              <td style="text-align:right">
                <button class="small" ?disabled=${this.busy!==""} @click=${()=>this.allowHost(t,i)}>
                  Allow
                </button>
              </td>
            </tr>`)}
        </table>
      </div>
    `:l}renderReview(t){const e=this.reviews[t.id];return r`
      <h4>${e?.exact?"What it may do":"What its code does"}</h4>
      ${e?r`<p class="hint" style="margin:0 0 8px">
              ${e.version}.
              ${e.exact?"An add-on declares its rights, and Home Assistant holds it to them.":"Found by reading it, without running any of it. What is put together while it runs does not show."}
            </p>
            ${At(e,!t.isolation_active)}`:r`<button class="small" ?disabled=${this.busy!==""} @click=${()=>this.read(t)}>
            Read it now
          </button>`}
    `}renderDetails(t){const e=this.refs[t.id]??[],s=e.filter(i=>i.kind==="branch"),a=t.ref_kind==="branch";return r`
      <div style="margin-top:16px; border-top:1px solid var(--psm-line); padding-top:14px">
        <dl>
          <dt>URL</dt><dd class="mono">${t.url}</dd>
          <dt>Tracking</dt><dd>${fe(t)}</dd>
          <dt>Installed ref</dt><dd class="mono">${t.installed_ref?.slice(0,12)??"none"}</dd>
          <dt>Last checked</dt><dd>${t.last_checked??"never"}</dd>
        </dl>

        <h4>Source</h4>
        <div class="grid2">
          <label>
            <span>Credential</span>
            <select @change=${i=>this.patch(t,{credential_id:i.target.value})}>
              <option value="" ?selected=${!t.credential_id}>none</option>
              ${this.credentials.map(i=>r`<option value=${i.id} ?selected=${i.id===t.credential_id}>
                  ${i.label}
                </option>`)}
            </select>
          </label>

          <label>
            <span>Release channel</span>
            <select
              @change=${i=>this.patch(t,{ref_kind:i.target.value,clear_pin:!0})}
            >
              <option value="tag" ?selected=${!a}>newest tag</option>
              <option value="branch" ?selected=${a}>rolling, follow a branch</option>
            </select>
          </label>
        </div>

        <h4>Version</h4>
        <div class="grid2">
          ${a?r`<label>
                <span>Branch to follow</span>
                <select
                  @change=${i=>this.patch(t,{pinned_ref:i.target.value})}
                >
                  <option value="">default branch</option>
                  ${s.map(i=>r`<option value=${i.name} ?selected=${i.name===t.pinned_ref}>
                      ${i.name}
                    </option>`)}
                </select>
              </label>`:r`<label>
                <span>Pin to a tag</span>
                <select
                  @change=${i=>{const n=i.target.value;this.patch(t,n?{pinned_ref:n}:{clear_pin:!0})}}
                >
                  <option value="" ?selected=${!t.pinned_ref}>track the newest</option>
                  ${t.pinned_ref&&!e.some(i=>i.kind==="tag"&&i.name===t.pinned_ref)?r`<option value=${t.pinned_ref} selected>
                        ${t.pinned_label??t.pinned_ref}
                      </option>`:l}
                  ${[...e].filter(i=>i.kind==="tag").sort(rt).map(i=>r`<option value=${i.name} ?selected=${i.name===t.pinned_ref}>
                        ${i.name}${Et(t,i)?` (held until ${T(i.eligible_at)})`:""}
                      </option>`)}
                </select>
              </label>`}

          <label>
            <span>Install a specific ref now</span>
            <select @change=${i=>this.install(t,i.target.value)}>
              <option value="">choose a ref…</option>
              ${[...e].sort(rt).map(i=>r`<option value=${i.name}>
                  ${i.name} (${i.kind}${Et(t,i)?`, held until ${T(i.eligible_at)}`:""})
                </option>`)}
            </select>
          </label>
        </div>

        ${a?r`<p class="hint" style="margin:0">
              A rolling repository updates whenever the branch moves, so the version shown is
              the branch and its head commit.
            </p>`:r`<form @submit=${i=>this.pinCommit(i,t)}>
              <label>
                <span>Or pin an exact commit</span>
                <div class="row" style="flex-wrap:nowrap">
                  <input class="grow mono" name="sha" placeholder="commit hash" autocomplete="off" />
                  <button type="submit" ?disabled=${this.busy!==""}>Pin</button>
                </div>
              </label>
            </form>`}
        ${t.pinned?r`<p class="hint" style="margin:0">
              Pinned to ${t.pinned_label??t.pinned_ref}. Automatic updates leave a pin
              alone; newer releases are still reported. Choose "track the newest" to move on.
            </p>`:l}

        <h4>Updates</h4>
        <label class="inline">
          <input
            type="checkbox"
            .checked=${t.auto_update}
            @change=${i=>this.patch(t,{auto_update:i.target.checked})}
          />
          Install updates automatically${t.pinned?" (not while pinned)":""}
        </label>
        ${t.category==="integration"?r`<label class="inline">
              <input
                type="checkbox"
                .checked=${t.hot_reload}
                @change=${i=>this.patch(t,{hot_reload:i.target.checked})}
              />
              Apply updates without restarting Home
              Assistant${t.isolation_active?"":", if the repository supports it"}
            </label>`:l}

        ${t.category==="integration"?this.renderProcess(t):l}
        ${t.category==="theme"?l:this.renderReview(t)}
        ${this.renderMinAge(t)} ${this.renderRefs(t,e)}
      </div>
    `}renderMinAge(t){const e=!!t.min_age_days;return r`
      <h4>Minimum release age</h4>
      <label class="inline">
        <input
          type="checkbox"
          .checked=${e}
          @change=${s=>this.patch(t,{min_age_days:s.target.checked?St:null})}
        />
        Only install releases public for at least
        <input
          type="number"
          min="1"
          max="3650"
          style="width:5em; padding:4px 8px"
          .value=${String(t.min_age_days??St)}
          ?disabled=${!e}
          @change=${s=>{const a=Number.parseInt(s.target.value,10);a>0&&this.patch(t,{min_age_days:a})}}
        />
        days
      </label>
      <p class="hint" style="margin:0">
        A compromised release is usually caught within days. Age counts from the host's release
        date, or from when this add-on first saw the commit, never from dates inside git, which
        anyone can write. Moving a tag starts its clock again. Applies to every install,
        including pins and refs installed by hand, and to the Python packages an integration
        brings along.
      </p>
      ${e||t.age_exceptions.length?this.renderExceptions(t):l}
    `}renderExceptions(t){return r`
      <h4>Exceptions</h4>
      ${t.age_exceptions.length?r`<div class="scroll"><table class="list">
            <tr><th>Commit</th><th>Note</th><th>Added</th><th></th></tr>
            ${t.age_exceptions.map(e=>r`<tr>
                <td class="mono" title=${e.sha}>${e.sha.slice(0,12)}</td>
                <td>${e.note??""}</td>
                <td>${T(e.added_at)}</td>
                <td style="text-align:right">
                  <button class="small" @click=${()=>this.removeException(t,e.sha)}>
                    Remove
                  </button>
                </td>
              </tr>`)}
          </table></div>`:r`<p class="hint" style="margin:0 0 6px">
            None. An exception lets one exact commit in early, for an urgent fix.
          </p>`}
      <form class="row" style="margin-top:8px" @submit=${e=>this.addException(e,t)}>
        <input
          class="grow mono"
          name="sha"
          placeholder="full 40 character commit hash"
          autocomplete="off"
          .value=${this.exceptionDraft[t.id]??""}
        />
        <input class="grow" name="note" placeholder="why, e.g. urgent security fix" />
        <button type="submit" ?disabled=${this.busy!==""}>Add exception</button>
      </form>
    `}renderRefs(t,e){if(!e.length)return l;const s=!!t.min_age_days;return r`
      <h4>Branches and tags</h4>
      <div class="scroll">
        <table class="list">
          <tr>
            <th>Ref</th><th>Commit</th><th>Public for</th>${s?r`<th>Minimum age</th>`:l}
          </tr>
          ${[...e].sort(rt).map(a=>r`<tr>
              <td>${a.name} <span class="hint">${a.kind}</span></td>
              <td class="mono" style="white-space:nowrap" title=${a.sha}>${a.sha.slice(0,7)}</td>
              <td
                title=${a.source==="release"?`released ${T(a.published_at)}`:`first seen ${T(a.first_seen)}`}
              >
                ${ye(a.age_days)}${a.source==="release"?" (release)":""}
              </td>
              ${s?r`<td>
                    ${a.exempt?r`<span class="pill ok">exception</span>`:a.eligible?r`<span class="pill ok">old enough</span>`:r`<div class="row" style="gap:6px">
                            <span class="pill warn">until ${T(a.eligible_at)}</span>
                            <button
                              class="small"
                              title="Fill in the exception form with this commit"
                              @click=${()=>this.exceptionDraft={...this.exceptionDraft,[t.id]:a.sha}}
                            >
                              Allow early…
                            </button>
                          </div>`}
                  </td>`:l}
            </tr>`)}
        </table>
      </div>
    `}async act(t,e,s){this.busy=t,this.error="",this.notice="";try{const a=await e();this.notice=typeof s=="function"?s(a):s,await this.load(),this.expanded&&await this.loadRefs(this.expanded)}catch(a){await this.load(),this.error=a instanceof y?`${a.message}${a.detail?` — ${a.detail}`:""}`:String(a)}finally{this.busy=""}}onAdd(t){t.preventDefault();const e=new FormData(t.target),s={url:String(e.get("url")??"").trim(),credential_id:String(e.get("credential_id")??"")||null,category:String(e.get("category")??"")||null,ref_kind:String(e.get("ref_kind")??"tag"),pinned_ref:String(e.get("pinned_ref")??"").trim()||null,auto_update:e.get("auto_update")==="on"};this.act("add",async()=>{await d.repos.add(s),this.adding=!1},"Repository added")}install(t,e){e!==""&&(t.category==="integration"&&t.isolated&&!t.access?this.ask(t,e):this.installNow(t,e))}async ask(t,e){this.error=this.notice="";const{[t.id]:s,...a}=this.reviews;this.reviews=a,this.asking={id:t.id,ref:e},await this.read(t,e),this.reviews[t.id]||(this.asking=void 0)}async read(t,e){this.busy=t.id;try{this.reviews={...this.reviews,[t.id]:await d.repos.review(t.id,e)}}catch(s){this.error=s instanceof y?s.message:String(s)}finally{this.busy=""}}async installNow(t,e,s){let a=!1;await this.act(t.id,async()=>{try{const i=await d.repos.install(t.id,e,s);return this.asking=void 0,i}catch(i){if(!(i instanceof y)||i.code!=="AsksForMore")throw i;a=!0;return}},i=>i?this.installed(t,i):""),a&&await this.ask(this.items.find(i=>i.id===t.id)??t,e)}installed(t,e){return e.reloaded?`Installed ${t.slug} and loaded it, no restart needed`:t.category!=="integration"?`Installed ${t.slug}`:`Installed ${t.slug}. ${e.reload_note??"Restart Home Assistant to load it."}`}async isolate(t,e){const s=e&&!!this.helper?.isolates&&!t.access;await this.act(t.id,async()=>{if(await d.repos.patch(t.id,{isolated:e}),!(!t.installed_ref||s))return await d.repos.install(t.id,t.installed_ref)},a=>a?this.installed(t,a):"Saved"),s&&t.installed_ref&&await this.ask(t,t.installed_ref)}allow(t,e){this.act(t.id,()=>d.repos.setAccess(t.id,e),({note:s})=>s?`Saved, but ${s}`:"Saved, and it has started again with that")}allowHost(t,e){const s=t.access;if(!s)return;const a={...s.network,hosts:[...s.network.hosts??[],e]},n=/^(10\.|127\.|169\.254\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|f[cde])/i.test(e)?"lan":"internet";a[n]==="none"&&(a[n]="listed"),this.allow(t,{permissions:s.permissions,devices:s.devices,network:a})}move(t,e){this.act(t.id,()=>d.repos.setMachine(t.id,e),({note:s})=>s?`Saved, but ${s}`:`It runs on ${e??"this machine"} now`)}takeOver(t){this.act("hacs",async()=>{const e=[];for(const s of t)try{const{modified:a,note:i}=await d.hacs.takeOver(s.id);a.length&&e.push(`${s.full_name} has files that were changed by hand, and the next update replaces them: ${a.join(", ")}`),i&&e.push(i)}catch(a){e.push(`${s.full_name}: ${a instanceof y?a.message:String(a)}`)}return e},e=>e.join(". ")||`Took over ${t.map(s=>s.full_name).join(", ")}`)}refresh(t){this.act(t.id,()=>d.repos.refresh(t.id),`Checked ${t.slug}`)}uninstall(t){this.act(t.id,async()=>{const e=await d.repos.uninstall(t.id);if(e.modified.length)throw new y(409,"Modified",`Locally modified files were left alone: ${e.modified.join(", ")}`)},`Uninstalled ${t.slug}`)}deleteRepo(t){this.act(t.id,()=>d.repos.remove(t.id),`Removed ${t.slug}`)}patch(t,e){this.act(t.id,()=>d.repos.patch(t.id,e),"Saved")}pinCommit(t,e){t.preventDefault();const s=t.target,a=String(new FormData(s).get("sha")??"").trim();a&&this.act(e.id,async()=>{const i=await d.repos.patch(e.id,{pinned_ref:a});return s.reset(),i},i=>`Pinned ${e.slug} to ${i.pinned_label??i.pinned_ref}`)}addException(t,e){t.preventDefault();const s=t.target,a=new FormData(s),i=String(a.get("sha")??"").trim(),n=String(a.get("note")??"").trim();i&&this.act(e.id,async()=>{await d.repos.addException(e.id,i,n),s.reset();const{[e.id]:o,...u}=this.exceptionDraft;this.exceptionDraft=u},`Exception added: ${i.slice(0,12)} can be installed now`)}removeException(t,e){this.act(t.id,()=>d.repos.removeException(t.id,e),`Exception for ${e.slice(0,12)} removed`)}async loadProcess(t){if(t.category==="integration")try{this.processes={...this.processes,[t.id]:await d.repos.process(t.id)},this.machines=(await d.machines.list()).machines}catch{}}async loadRefs(t){const e=this.items.find(s=>s.id===t);e&&this.loadProcess(e);try{this.refs={...this.refs,[t]:await d.repos.refs(t)}}catch{this.refs={...this.refs,[t]:[]}}}async toggle(t){if(this.expanded===t.id){this.expanded="";return}this.expanded=t.id,this.refs[t.id]||await this.loadRefs(t.id)}checkAll(){this.act("all",async()=>{const t=await d.updates.check(),e=t.held_back?.length??0;this.notice=`Checked ${t.checked}, ${t.updates.length} with updates${e?`, ${e} held back by minimum age`:""}${Object.keys(t.asking??{}).length?`, ${Object.keys(t.asking??{}).length} asking for more`:""}${t.skipped_locked?`, ${t.skipped_locked} skipped while locked`:""}`},"")}};g.styles=[z,F];b([_({attribute:!1})],g.prototype,"status",2);b([_({attribute:!1})],g.prototype,"credentials",2);b([p()],g.prototype,"items",2);b([p()],g.prototype,"busy",2);b([p()],g.prototype,"error",2);b([p()],g.prototype,"notice",2);b([p()],g.prototype,"adding",2);b([p()],g.prototype,"expanded",2);b([p()],g.prototype,"refs",2);b([p()],g.prototype,"exceptionDraft",2);b([p()],g.prototype,"options",2);b([p()],g.prototype,"reviews",2);b([p()],g.prototype,"asking",2);b([p()],g.prototype,"processes",2);b([p()],g.prototype,"machines",2);b([p()],g.prototype,"hacs",2);b([p()],g.prototype,"helper",2);g=b([B("psm-repos-view")],g);var we=Object.defineProperty,_e=Object.getOwnPropertyDescriptor,k=(t,e,s,a)=>{for(var i=a>1?void 0:a?_e(e,s):e,n=t.length-1,o;n>=0;n--)(o=t[n])&&(i=(a?o(e,s,i):o(i))||i);return a&&i&&we(e,s,i),i};let f=class extends A{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.scanned=[],this.scannedHost="",this.removing=""}connectedCallback(){super.connectedCallback(),this.loadHelper(),this.loadCertificates(),this.loadMachines()}async loadMachines(){try{this.machines=await d.machines.list()}catch{this.machines=void 0}}async loadCertificates(){try{this.certificates=await d.certificates.list()}catch{this.certificates=void 0}}async loadHelper(){try{this.helper=await d.helper.status()}catch{this.helper=void 0}}render(){return r`
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <h2>Trust a git host</h2>
        <p class="hint">
          GitHub and GitLab are trusted out of the box. Any other ssh host has to be confirmed
          once. Check the fingerprint against what the server operator publishes before accepting.
        </p>
        <form @submit=${this.onScan}>
          <div class="grid2">
            <label><span>Host</span><input name="host" required placeholder="gitea.lan" /></label>
            <label><span>Port</span><input name="port" type="number" value="22" /></label>
          </div>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Scan</button>
          </div>
        </form>

        ${this.scanned.length?r`
              <div style="margin-top:16px">
                <h3>${this.scannedHost} offered these keys</h3>
                <dl style="margin-top:10px">
                  ${this.scanned.map(t=>r`<dt>${t.type}</dt>
                      <dd class="mono">${t.fingerprint}</dd>`)}
                </dl>
                <div class="actions">
                  <button class="primary" ?disabled=${this.busy} @click=${this.onTrust}>
                    Trust these keys
                  </button>
                  <button @click=${()=>this.scanned=[]}>Discard</button>
                </div>
              </div>
            `:l}
      </div>

      <div class="card">
        <h2>Trusted certificates</h2>
        <p class="hint">
          For servers of your own whose certificates come from an authority of your own. Home
          Assistant trusts it at once, and at every start, also after an update. Whoever holds the
          key of an authority can pass for any server, so add only one you know.
        </p>
        ${this.certificates?.map(t=>this.certificate(t))}
        <form @submit=${this.onCertificate}>
          <label>
            <span>Certificate of the authority (PEM)</span>
            <textarea
              name="pem"
              rows="5"
              required
              spellcheck="false"
              placeholder="-----BEGIN CERTIFICATE-----"
            ></textarea>
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Trust it</button>
          </div>
        </form>
      </div>

      ${this.machines?this.renderMachines(this.machines):l}

      <div class="card">
        <h2>Home Assistant</h2>
        <p class="hint">
          Newly installed integrations only load after a restart. Lovelace cards and themes do not
          need one.
        </p>
        <div class="actions">
          <button
            class="danger"
            ?disabled=${this.busy||!this.info?.supervisor}
            @click=${this.onRestart}
          >
            Restart Home Assistant
          </button>
        </div>
        ${this.info?.supervisor?l:r`<div class="banner warn" style="margin-top:12px">
              No Supervisor connection, so Core actions are unavailable. This is expected when
              running outside Home Assistant.
            </div>`}
      </div>

      <div class="card">
        <h2>Helper</h2>
        <p class="hint">
          A small integration that does in Home Assistant what an add-on cannot. It runs integrations
          in processes of their own, so that one that hangs or crashes takes only itself down, and
          loads their updates without a restart. Installing the helper itself needs one.
        </p>
        <p>${this.helperText()}</p>
        <div class="actions">
          ${this.helper?.state==="not_installed"||this.helper?.state==="outdated"?r`<button
                class="primary"
                ?disabled=${this.busy||!this.info?.supervisor}
                @click=${this.onInstallHelper}
              >
                ${this.helper?.state==="outdated"?"Update the helper":"Install the helper"}
              </button>`:l}
          <button ?disabled=${this.busy} @click=${()=>{this.loadHelper()}}>Check again</button>
        </div>
      </div>

      <div class="card">
        <h2>About</h2>
        <dl style="margin-top:10px">
          <dt>Version</dt>
          <dd>${this.info?.version??"unknown"}</dd>
          <dt>Supervisor</dt>
          <dd>${this.info?.supervisor?"connected":"not available"}</dd>
          ${this.info?.dev_mode?r`<dt>Mode</dt><dd>development</dd>`:l}
        </dl>
      </div>
    `}renderMachines(t){return r`
      <div class="card">
        <h2>Other machines</h2>
        <p class="hint">
          An integration can run on another machine, next to the device it is for: a Bluetooth or
          serial adapter in the garage, say. Home Assistant shows it as if it were here.
        </p>
        ${t.machines.map(e=>this.machine(e,t.home_assistant))}
        <h4>Add one</h4>
        <p class="hint" style="margin:0 0 8px">
          It needs Docker. Start this there, and it shows a code (with
          <code>docker logs psm-agent</code>):
        </p>
        ${t.command?r`<textarea readonly rows="5" @focus=${e=>e.target.select()}>
${t.command}</textarea
            >`:r`<div class="banner warn">
              Home Assistant does not know its own address in the home network. Set it under
              Settings, System, Network.
            </div>`}
        <form @submit=${this.onPair} style="margin-top:12px">
          <div class="grid2">
            <label><span>Name</span><input name="name" required placeholder="Garage" /></label>
            <label><span>Address</span><input name="address" required placeholder="192.168.1.20" /></label>
            <label>
              <span>Port</span>
              <input name="port" type="number" min="1" max="65535" value=${String(t.port)} />
            </label>
            <label>
              <span>Code</span>
              <input name="code" class="mono" required autocomplete="off" spellcheck="false" />
            </label>
          </div>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Add</button>
          </div>
        </form>
      </div>
    `}machine(t,e){const s=t.home_assistant&&t.home_assistant!==e;return r`
      <div style="margin:14px 0">
        <div class="row">
          <h3 class="grow">${t.name}</h3>
          <span class="pill ${t.problem?"bad":s?"warn":"ok"}">
            ${t.problem?"does not answer":s?"other version":"ready"}
          </span>
          <button
            class="small"
            ?disabled=${this.busy||t.used_by.length>0}
            title=${t.used_by.length?`${t.used_by.join(", ")} runs there`:""}
            @click=${()=>this.onForget(t)}
          >
            Remove
          </button>
        </div>
        <p class="hint" style="margin:2px 0 0">
          ${t.address}:${t.port}${t.used_by.length?`, runs ${t.used_by.join(", ")}`:""}
          ${t.problem?r`<br />${t.problem}`:l}
          ${s?r`<br />It has Home Assistant ${t.home_assistant} and needs ${e}, the same
                as here. Remove the container there and start it again with the command below. It
                stays paired.`:l}
        </p>
      </div>
    `}onPair(t){t.preventDefault();const e=t.target,s=new FormData(e),a=i=>String(s.get(i)??"").trim();this.run(async()=>{const i=a("name");this.machines=await d.machines.pair({name:i,address:a("address"),port:Number(a("port")),code:a("code")}),this.notice=`${i} is paired. Choose it in the details of an integration.`,e.reset()})}onForget(t){this.run(async()=>{this.machines=await d.machines.forget(t.name),this.notice=`Removed ${t.name}`})}certificate(t){const e=new Date(t.not_after),s=e.getTime()-Date.now()<60*864e5;return r`
      <div style="margin:14px 0">
        <h3>${t.title}</h3>
        <dl style="margin-top:8px">
          <dt>Fingerprint</dt>
          <dd class="mono" style="overflow-wrap:anywhere">${t.fingerprint}</dd>
          <dt>Valid until</dt>
          <dd>${e.toLocaleDateString()}${s?" (soon)":l}</dd>
          <dt>Home Assistant</dt>
          <dd>
            ${t.trusted===null?"will trust it once the helper is up to date and has started":t.trusted?"trusts it":"does not trust it, see its log"}
          </dd>
        </dl>
        <div class="actions">
          ${this.removing===t.fingerprint?r`<button
                  class="danger"
                  ?disabled=${this.busy}
                  @click=${()=>this.onRemoveCertificate(t)}
                >
                  Remove ${t.title}
                </button>
                <button @click=${()=>this.removing=""}>Keep it</button>`:r`<button ?disabled=${this.busy} @click=${()=>this.removing=t.fingerprint}>
                Remove
              </button>`}
        </div>
      </div>
    `}onCertificate(t){t.preventDefault();const e=t.target,s=String(new FormData(e).get("pem")??"");this.run(async()=>{const a=new Set(this.certificates?.map(n=>n.fingerprint));this.certificates=await d.certificates.add(s);const i=this.certificates.filter(n=>!a.has(n.fingerprint));this.notice=i.length?`Added ${i.map(n=>n.title).join(", ")}`:"That one was here already",e.reset()})}onRemoveCertificate(t){this.run(async()=>{this.certificates=await d.certificates.remove(t.fingerprint),this.removing="",this.notice=`Removed ${t.title}. Home Assistant stops trusting it at its next start.`})}async run(t){this.busy=!0,this.error="",this.notice="";try{await t()}catch(e){this.error=e instanceof y?e.message:String(e)}finally{this.busy=!1}}onScan(t){t.preventDefault();const e=new FormData(t.target),s=String(e.get("host")??"").trim(),a=Number(e.get("port")??22);this.run(async()=>{const i=await d.hosts.scan(s,a);this.scanned=i.keys,this.scannedHost=`${i.host}:${i.port}`})}onTrust(){this.run(async()=>{const t=await d.hosts.trust(this.scanned.map(e=>e.line));this.notice=`Added ${t.added} host ${t.added===1?"key":"keys"}`,this.scanned=[]})}helperText(){const t=this.helper;if(!t)return"Checking…";switch(t.state){case"active":return`Active (helper ${t.running_version}).`;case"restart_needed":return"Installed. Restart Home Assistant once to start it.";case"outdated":return`Active (helper ${t.running_version}); version ${t.bundled_version} is available.`;default:return"Not installed: integrations run inside Home Assistant, and their updates need a restart."}}onInstallHelper(){this.run(async()=>{this.helper=await d.helper.install(),this.notice="Helper installed. Restart Home Assistant once to start it."})}onRestart(){this.run(async()=>{await d.core.restart(),this.notice="Restart requested. Home Assistant will be unreachable for a moment."})}};f.styles=[z,F];k([_({attribute:!1})],f.prototype,"info",2);k([p()],f.prototype,"busy",2);k([p()],f.prototype,"error",2);k([p()],f.prototype,"notice",2);k([p()],f.prototype,"scanned",2);k([p()],f.prototype,"scannedHost",2);k([p()],f.prototype,"helper",2);k([p()],f.prototype,"certificates",2);k([p()],f.prototype,"removing",2);k([p()],f.prototype,"machines",2);f=k([B("psm-settings-view")],f);var ke=Object.defineProperty,xe=Object.getOwnPropertyDescriptor,q=(t,e,s,a)=>{for(var i=a>1?void 0:a?xe(e,s):e,n=t.length-1,o;n>=0;n--)(o=t[n])&&(i=(a?o(e,s,i):o(i))||i);return a&&i&&ke(e,s,i),i};let R=class extends A{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.mode="none"}render(){return r`
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok">${this.notice}</div>`:l}
      ${this.status.passphrase_set?this.renderConfigured():this.renderSetup()}
      ${this.renderExplainer()}
    `}renderSetup(){return r`
      <div class="card">
        <h2>Set a passphrase</h2>
        <p class="hint">
          Optional. Credentials in the protected tier are encrypted with this passphrase, which is
          never written to disk. The vault locks on every add-on restart until you re-enter it.
        </p>
        <form @submit=${this.onCreate}>
          <label>
            <span>Passphrase, at least 10 characters</span>
            <input name="passphrase" type="password" autocomplete="new-password" required />
          </label>
          <label>
            <span>Confirm</span>
            <input name="confirm" type="password" autocomplete="new-password" required />
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">
              ${this.busy?"Calibrating…":"Set passphrase"}
            </button>
          </div>
        </form>
      </div>
    `}renderConfigured(){const{unlocked:t,retry_after:e,failed_attempts:s,kdf_n:a}=this.status;return r`
      <div class="card">
        <div class="row">
          <h2 class="grow">Vault</h2>
          <span class="pill ${t?"ok":"warn"}">${t?"unlocked":"locked"}</span>
        </div>
        <p class="hint">
          ${t?"Protected credentials are available until the add-on restarts.":"Protected repositories cannot be reached until you unlock."}
        </p>

        ${t?this.renderUnlocked():this.renderUnlock(e,s)}

        <dl style="margin-top:16px">
          <dt>Key derivation</dt>
          <dd>scrypt, cost ${a??"unknown"}</dd>
          <dt>Auto lock</dt>
          <dd>
            ${this.status.auto_lock_minutes>0?`after ${this.status.auto_lock_minutes} idle minutes`:"disabled"}
          </dd>
        </dl>
      </div>
      ${this.mode==="change"?this.renderChange():l}
      ${this.mode==="remove"?this.renderRemove():l}
    `}renderUnlock(t,e){return r`
      <form @submit=${this.onUnlock}>
        <label>
          <span>Passphrase</span>
          <input name="passphrase" type="password" autocomplete="current-password" required />
        </label>
        ${t>0?r`<div class="banner warn">
              ${e} failed ${e===1?"attempt":"attempts"}. Wait
              ${Math.ceil(t)}s before trying again.
            </div>`:l}
        <div class="actions">
          <button class="primary" ?disabled=${this.busy||t>0} type="submit">Unlock</button>
        </div>
      </form>
    `}renderUnlocked(){return r`
      <div class="actions">
        <button @click=${this.onLock} ?disabled=${this.busy}>Lock now</button>
        <button @click=${()=>this.mode=this.mode==="change"?"none":"change"}>
          Change passphrase
        </button>
        <button class="danger" @click=${()=>this.mode=this.mode==="remove"?"none":"remove"}>
          Remove passphrase
        </button>
      </div>
    `}renderChange(){return r`
      <div class="card">
        <h3>Change passphrase</h3>
        <p class="hint">Secrets are re-wrapped, not re-encrypted, so this is quick.</p>
        <form @submit=${this.onChange}>
          <label><span>Current</span><input name="current" type="password" required /></label>
          <label><span>New</span><input name="next" type="password" required /></label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Change</button>
            <button type="button" @click=${()=>this.mode="none"}>Cancel</button>
          </div>
        </form>
      </div>
    `}renderRemove(){return r`
      <div class="card">
        <h3>Remove passphrase</h3>
        <div class="banner warn">
          Every protected credential moves down to the unattended tier, where it is protected only
          by a key file on disk. Background updates will keep working after a reboot.
        </div>
        <form @submit=${this.onRemove}>
          <label><span>Confirm with your passphrase</span><input name="passphrase" type="password" required /></label>
          <div class="actions">
            <button class="danger" ?disabled=${this.busy} type="submit">Remove passphrase</button>
            <button type="button" @click=${()=>this.mode="none"}>Cancel</button>
          </div>
        </form>
      </div>
    `}renderExplainer(){return r`
      <div class="card">
        <h3>What the two tiers mean</h3>
        <dl style="margin-top:10px">
          <dt><span class="pill plain">unattended</span></dt>
          <dd>
            Encrypted with a key file on disk, excluded from Home Assistant backups. Survives
            reboots so updates run without you. Does not protect against someone with root access.
          </dd>
          <dt style="margin-top:8px"><span class="pill plain">protected</span></dt>
          <dd>
            Encrypted with your passphrase. Protects against a stolen device or backup. Unavailable
            until unlocked, so these repositories are skipped by background checks while locked.
          </dd>
        </dl>
      </div>
    `}async run(t,e){this.busy=!0,this.error="",this.notice="";try{const s=await t();this.notice=e,this.mode="none",this.dispatchEvent(new CustomEvent("vault-changed",{detail:s,bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof y?s.message:String(s),this.dispatchEvent(new CustomEvent("vault-refresh",{bubbles:!0,composed:!0}))}finally{this.busy=!1}}onCreate(t){t.preventDefault();const e=t.target,s=new FormData(e),a=String(s.get("passphrase")??"");if(a!==String(s.get("confirm")??"")){this.error="The two passphrases do not match";return}this.run(()=>d.vault.setPassphrase(a),"Passphrase set, vault unlocked")}onUnlock(t){t.preventDefault();const e=new FormData(t.target);this.run(()=>d.vault.unlock(String(e.get("passphrase")??"")),"Vault unlocked")}onLock(){this.run(()=>d.vault.lock(),"Vault locked")}onChange(t){t.preventDefault();const e=new FormData(t.target);this.run(()=>d.vault.change(String(e.get("current")??""),String(e.get("next")??"")),"Passphrase changed")}onRemove(t){t.preventDefault();const e=new FormData(t.target);this.run(()=>d.vault.remove(String(e.get("passphrase")??"")),"Passphrase removed")}};R.styles=[z,F];q([_({attribute:!1})],R.prototype,"status",2);q([p()],R.prototype,"busy",2);q([p()],R.prototype,"error",2);q([p()],R.prototype,"notice",2);q([p()],R.prototype,"mode",2);R=q([B("psm-vault-view")],R);var Ae=Object.defineProperty,Se=Object.getOwnPropertyDescriptor,V=(t,e,s,a)=>{for(var i=a>1?void 0:a?Se(e,s):e,n=t.length-1,o;n>=0;n--)(o=t[n])&&(i=(a?o(e,s,i):o(i))||i);return a&&i&&Ae(e,s,i),i};const Ee=[["repos","Repositories"],["credentials","Credentials"],["vault","Vault"],["settings","Settings"]],Ce=dt`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--psm-bg);
    color: var(--psm-fg);
    font: 14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  .page {
    max-width: 940px;
    margin: 0 auto;
    padding: 20px 16px 48px;
  }
  h1 {
    margin: 0 0 14px;
    font-size: 22px;
    font-weight: 600;
  }
  nav {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    border-bottom: 1px solid var(--psm-line);
    margin-bottom: 16px;
  }
  button.tab {
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    padding: 9px 14px;
    color: var(--psm-muted);
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }
  button.tab:hover {
    color: var(--psm-fg);
  }
  button.tab.active {
    color: var(--psm-accent);
    border-bottom-color: var(--psm-accent);
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
  }
  .dot.ok {
    background: var(--psm-ok);
  }
  .dot.warn {
    background: var(--psm-warn);
  }
`;let H=class extends A{constructor(){super(...arguments),this.tab="repos",this.credentials=[],this.fatal=""}connectedCallback(){super.connectedCallback(),this.bootstrap(),this.addEventListener("vault-changed",t=>{this.status=t.detail,this.loadCredentials()}),this.addEventListener("vault-refresh",()=>{this.loadStatus()}),this.addEventListener("credentials-changed",()=>{this.loadCredentials()})}render(){if(this.fatal)return r`<div class="page"><div class="banner bad">${this.fatal}</div></div>`;if(!this.status)return r`<div class="page"><div class="empty">Loading…</div></div>`;const t=this.status.passphrase_set&&!this.status.unlocked;return r`
      <div class="page">
        <h1>Private Sources</h1>
        <nav>
          ${Ee.map(([e,s])=>r`
              <button class="tab ${this.tab===e?"active":""}" @click=${()=>this.tab=e}>
                ${s}
                ${e==="vault"&&this.status?.passphrase_set?r`<span class="dot ${this.status.unlocked?"ok":"warn"}"></span>`:l}
              </button>
            `)}
        </nav>

        ${t&&this.tab!=="vault"?r`<div class="banner warn">
              The vault is locked. Protected repositories cannot be reached until you unlock it on
              the Vault tab.
            </div>`:l}

        <main>${this.renderTab()}</main>
      </div>
    `}renderTab(){const t=this.status;switch(this.tab){case"vault":return r`<psm-vault-view .status=${t}></psm-vault-view>`;case"credentials":return r`<psm-credentials-view .status=${t}></psm-credentials-view>`;case"settings":return r`<psm-settings-view .info=${this.info}></psm-settings-view>`;default:return r`<psm-repos-view
          .status=${t}
          .credentials=${this.credentials}
        ></psm-repos-view>`}}async bootstrap(){this.applyTheme();try{const[t,e]=await Promise.all([d.info(),d.vault.status()]);this.info=t,this.status=e,await this.loadCredentials()}catch(t){this.fatal=t instanceof y?t.message:String(t)}}async applyTheme(){const t=window.matchMedia("(prefers-color-scheme: dark)").matches;try{const e=await d.theme(t),s=document.documentElement;for(const[a,i]of Object.entries(e.variables))s.style.setProperty(`--${a}`,i)}catch{}}async loadStatus(){try{this.status=await d.vault.status()}catch{}}async loadCredentials(){try{this.credentials=await d.credentials.list()}catch{this.credentials=[]}}};H.styles=[z,F,Ce];V([p()],H.prototype,"tab",2);V([p()],H.prototype,"status",2);V([p()],H.prototype,"info",2);V([p()],H.prototype,"credentials",2);V([p()],H.prototype,"fatal",2);H=V([B("psm-app")],H);
