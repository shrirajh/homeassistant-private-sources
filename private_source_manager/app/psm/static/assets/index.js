(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const i of document.querySelectorAll('link[rel="modulepreload"]'))n(i);new MutationObserver(i=>{for(const a of i)if(a.type==="childList")for(const o of a.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&n(o)}).observe(document,{childList:!0,subtree:!0});function s(i){const a={};return i.integrity&&(a.integrity=i.integrity),i.referrerPolicy&&(a.referrerPolicy=i.referrerPolicy),i.crossOrigin==="use-credentials"?a.credentials="include":i.crossOrigin==="anonymous"?a.credentials="omit":a.credentials="same-origin",a}function n(i){if(i.ep)return;i.ep=!0;const a=s(i);fetch(i.href,a)}})();const Ce=globalThis,Me=Ce.ShadowRoot&&(Ce.ShadyCSS===void 0||Ce.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,ze=Symbol(),Ke=new WeakMap;let vt=class{constructor(t,s,n){if(this._$cssResult$=!0,n!==ze)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=s}get styleSheet(){let t=this.o;const s=this.t;if(Me&&t===void 0){const n=s!==void 0&&s.length===1;n&&(t=Ke.get(s)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),n&&Ke.set(s,t))}return t}toString(){return this.cssText}};const Et=e=>new vt(typeof e=="string"?e:e+"",void 0,ze),W=(e,...t)=>{const s=e.length===1?e[0]:t.reduce((n,i,a)=>n+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+e[a+1],e[0]);return new vt(s,e,ze)},Pt=(e,t)=>{if(Me)e.adoptedStyleSheets=t.map(s=>s instanceof CSSStyleSheet?s:s.styleSheet);else for(const s of t){const n=document.createElement("style"),i=Ce.litNonce;i!==void 0&&n.setAttribute("nonce",i),n.textContent=s.cssText,e.appendChild(n)}},Je=Me?e=>e:e=>e instanceof CSSStyleSheet?(t=>{let s="";for(const n of t.cssRules)s+=n.cssText;return Et(s)})(e):e;const{is:Ot,defineProperty:Tt,getOwnPropertyDescriptor:Rt,getOwnPropertyNames:It,getOwnPropertySymbols:Ht,getPrototypeOf:Dt}=Object,Te=globalThis,Ze=Te.trustedTypes,Nt=Ze?Ze.emptyScript:"",jt=Te.reactiveElementPolyfillSupport,ve=(e,t)=>e,Pe={toAttribute(e,t){switch(t){case Boolean:e=e?Nt:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let s=e;switch(t){case Boolean:s=e!==null;break;case Number:s=e===null?null:Number(e);break;case Object:case Array:try{s=JSON.parse(e)}catch{s=null}}return s}},Fe=(e,t)=>!Ot(e,t),Qe={attribute:!0,type:String,converter:Pe,reflect:!1,useDefault:!1,hasChanged:Fe};Symbol.metadata??=Symbol("metadata"),Te.litPropertyMetadata??=new WeakMap;let de=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,s=Qe){if(s.state&&(s.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((s=Object.create(s)).wrapped=!0),this.elementProperties.set(t,s),!s.noAccessor){const n=Symbol(),i=this.getPropertyDescriptor(t,n,s);i!==void 0&&Tt(this.prototype,t,i)}}static getPropertyDescriptor(t,s,n){const{get:i,set:a}=Rt(this.prototype,t)??{get(){return this[s]},set(o){this[s]=o}};return{get:i,set(o){const d=i?.call(this);a?.call(this,o),this.requestUpdate(t,d,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??Qe}static _$Ei(){if(this.hasOwnProperty(ve("elementProperties")))return;const t=Dt(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(ve("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(ve("properties"))){const s=this.properties,n=[...It(s),...Ht(s)];for(const i of n)this.createProperty(i,s[i])}const t=this[Symbol.metadata];if(t!==null){const s=litPropertyMetadata.get(t);if(s!==void 0)for(const[n,i]of s)this.elementProperties.set(n,i)}this._$Eh=new Map;for(const[s,n]of this.elementProperties){const i=this._$Eu(s,n);i!==void 0&&this._$Eh.set(i,s)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const s=[];if(Array.isArray(t)){const n=new Set(t.flat(1/0).reverse());for(const i of n)s.unshift(Je(i))}else t!==void 0&&s.push(Je(t));return s}static _$Eu(t,s){const n=s.attribute;return n===!1?void 0:typeof n=="string"?n:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){const t=new Map,s=this.constructor.elementProperties;for(const n of s.keys())this.hasOwnProperty(n)&&(t.set(n,this[n]),delete this[n]);t.size>0&&(this._$Ep=t)}createRenderRoot(){const t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Pt(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,s,n){this._$AK(t,n)}_$ET(t,s){const n=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,n);if(i!==void 0&&n.reflect===!0){const a=(n.converter?.toAttribute!==void 0?n.converter:Pe).toAttribute(s,n.type);this._$Em=t,a==null?this.removeAttribute(i):this.setAttribute(i,a),this._$Em=null}}_$AK(t,s){const n=this.constructor,i=n._$Eh.get(t);if(i!==void 0&&this._$Em!==i){const a=n.getPropertyOptions(i),o=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:Pe;this._$Em=i;const d=o.fromAttribute(s,a.type);this[i]=d??this._$Ej?.get(i)??d,this._$Em=null}}requestUpdate(t,s,n,i=!1,a){if(t!==void 0){const o=this.constructor;if(i===!1&&(a=this[t]),n??=o.getPropertyOptions(t),!((n.hasChanged??Fe)(a,s)||n.useDefault&&n.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(o._$Eu(t,n))))return;this.C(t,s,n)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,s,{useDefault:n,reflect:i,wrapped:a},o){n&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,o??s??this[t]),a!==!0||o!==void 0)||(this._$AL.has(t)||(this.hasUpdated||n||(s=void 0),this._$AL.set(t,s)),i===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(s){Promise.reject(s)}const t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[i,a]of this._$Ep)this[i]=a;this._$Ep=void 0}const n=this.constructor.elementProperties;if(n.size>0)for(const[i,a]of n){const{wrapped:o}=a,d=this[i];o!==!0||this._$AL.has(i)||d===void 0||this.C(i,void 0,a,d)}}let t=!1;const s=this._$AL;try{t=this.shouldUpdate(s),t?(this.willUpdate(s),this._$EO?.forEach(n=>n.hostUpdate?.()),this.update(s)):this._$EM()}catch(n){throw t=!1,this._$EM(),n}t&&this._$AE(s)}willUpdate(t){}_$AE(t){this._$EO?.forEach(s=>s.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(s=>this._$ET(s,this[s])),this._$EM()}updated(t){}firstUpdated(t){}};de.elementStyles=[],de.shadowRootOptions={mode:"open"},de[ve("elementProperties")]=new Map,de[ve("finalized")]=new Map,jt?.({ReactiveElement:de}),(Te.reactiveElementVersions??=[]).push("2.1.2");const We=globalThis,Xe=e=>e,Oe=We.trustedTypes,et=Oe?Oe.createPolicy("lit-html",{createHTML:e=>e}):void 0,$t="$lit$",V=`lit$${Math.random().toFixed(9).slice(2)}$`,bt="?"+V,Ut=`<${bt}>`,ie=document,be=()=>ie.createComment(""),ye=e=>e===null||typeof e!="object"&&typeof e!="function",qe=Array.isArray,Lt=e=>qe(e)||typeof e?.[Symbol.iterator]=="function",Ie=`[ 	
\f\r]`,ge=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,tt=/-->/g,st=/>/g,Q=RegExp(`>|${Ie}(?:([^\\s"'>=/]+)(${Ie}*=${Ie}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),it=/'/g,nt=/"/g,yt=/^(?:script|style|textarea|title)$/i,Mt=e=>(t,...s)=>({_$litType$:e,strings:t,values:s}),r=Mt(1),D=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),at=new WeakMap,se=ie.createTreeWalker(ie,129);function wt(e,t){if(!qe(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return et!==void 0?et.createHTML(t):t}const zt=(e,t)=>{const s=e.length-1,n=[];let i,a=t===2?"<svg>":t===3?"<math>":"",o=ge;for(let d=0;d<s;d++){const c=e[d];let p,g,f=-1,L=0;for(;L<c.length&&(o.lastIndex=L,g=o.exec(c),g!==null);)L=o.lastIndex,o===ge?g[1]==="!--"?o=tt:g[1]!==void 0?o=st:g[2]!==void 0?(yt.test(g[2])&&(i=RegExp("</"+g[2],"g")),o=Q):g[3]!==void 0&&(o=Q):o===Q?g[0]===">"?(o=i??ge,f=-1):g[1]===void 0?f=-2:(f=o.lastIndex-g[2].length,p=g[1],o=g[3]===void 0?Q:g[3]==='"'?nt:it):o===nt||o===it?o=Q:o===tt||o===st?o=ge:(o=Q,i=void 0);const B=o===Q&&e[d+1].startsWith("/>")?" ":"";a+=o===ge?c+Ut:f>=0?(n.push(p),c.slice(0,f)+$t+c.slice(f)+V+B):c+V+(f===-2?d:B)}return[wt(e,a+(e[s]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),n]};class we{constructor({strings:t,_$litType$:s},n){let i;this.parts=[];let a=0,o=0;const d=t.length-1,c=this.parts,[p,g]=zt(t,s);if(this.el=we.createElement(p,n),se.currentNode=this.el.content,s===2||s===3){const f=this.el.content.firstChild;f.replaceWith(...f.childNodes)}for(;(i=se.nextNode())!==null&&c.length<d;){if(i.nodeType===1){if(i.hasAttributes())for(const f of i.getAttributeNames())if(f.endsWith($t)){const L=g[o++],B=i.getAttribute(f).split(V),Ae=/([.?@])?(.*)/.exec(L);c.push({type:1,index:a,name:Ae[2],strings:B,ctor:Ae[1]==="."?Wt:Ae[1]==="?"?qt:Ae[1]==="@"?Bt:Re}),i.removeAttribute(f)}else f.startsWith(V)&&(c.push({type:6,index:a}),i.removeAttribute(f));if(yt.test(i.tagName)){const f=i.textContent.split(V),L=f.length-1;if(L>0){i.textContent=Oe?Oe.emptyScript:"";for(let B=0;B<L;B++)i.append(f[B],be()),se.nextNode(),c.push({type:2,index:++a});i.append(f[L],be())}}}else if(i.nodeType===8)if(i.data===bt)c.push({type:2,index:a});else{let f=-1;for(;(f=i.data.indexOf(V,f+1))!==-1;)c.push({type:7,index:a}),f+=V.length-1}a++}}static createElement(t,s){const n=ie.createElement("template");return n.innerHTML=t,n}}function pe(e,t,s=e,n){if(t===D)return t;let i=n!==void 0?s._$Co?.[n]:s._$Cl;const a=ye(t)?void 0:t._$litDirective$;return i?.constructor!==a&&(i?._$AO?.(!1),a===void 0?i=void 0:(i=new a(e),i._$AT(e,s,n)),n!==void 0?(s._$Co??=[])[n]=i:s._$Cl=i),i!==void 0&&(t=pe(e,i._$AS(e,t.values),i,n)),t}class Ft{constructor(t,s){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=s}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:s},parts:n}=this._$AD,i=(t?.creationScope??ie).importNode(s,!0);se.currentNode=i;let a=se.nextNode(),o=0,d=0,c=n[0];for(;c!==void 0;){if(o===c.index){let p;c.type===2?p=new _e(a,a.nextSibling,this,t):c.type===1?p=new c.ctor(a,c.name,c.strings,this,t):c.type===6&&(p=new Vt(a,this,t)),this._$AV.push(p),c=n[++d]}o!==c?.index&&(a=se.nextNode(),o++)}return se.currentNode=ie,i}p(t){let s=0;for(const n of this._$AV)n!==void 0&&(n.strings!==void 0?(n._$AI(t,n,s),s+=n.strings.length-2):n._$AI(t[s])),s++}}class _e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,s,n,i){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=t,this._$AB=s,this._$AM=n,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode;const s=this._$AM;return s!==void 0&&t?.nodeType===11&&(t=s.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,s=this){t=pe(this,t,s),ye(t)?t===l||t==null||t===""?(this._$AH!==l&&this._$AR(),this._$AH=l):t!==this._$AH&&t!==D&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):Lt(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==l&&ye(this._$AH)?this._$AA.nextSibling.data=t:this.T(ie.createTextNode(t)),this._$AH=t}$(t){const{values:s,_$litType$:n}=t,i=typeof n=="number"?this._$AC(t):(n.el===void 0&&(n.el=we.createElement(wt(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===i)this._$AH.p(s);else{const a=new Ft(i,this),o=a.u(this.options);a.p(s),this.T(o),this._$AH=a}}_$AC(t){let s=at.get(t.strings);return s===void 0&&at.set(t.strings,s=new we(t)),s}k(t){qe(this._$AH)||(this._$AH=[],this._$AR());const s=this._$AH;let n,i=0;for(const a of t)i===s.length?s.push(n=new _e(this.O(be()),this.O(be()),this,this.options)):n=s[i],n._$AI(a),i++;i<s.length&&(this._$AR(n&&n._$AB.nextSibling,i),s.length=i)}_$AR(t=this._$AA.nextSibling,s){for(this._$AP?.(!1,!0,s);t!==this._$AB;){const n=Xe(t).nextSibling;Xe(t).remove(),t=n}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}}class Re{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,s,n,i,a){this.type=1,this._$AH=l,this._$AN=void 0,this.element=t,this.name=s,this._$AM=i,this.options=a,n.length>2||n[0]!==""||n[1]!==""?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=l}_$AI(t,s=this,n,i){const a=this.strings;let o=!1;if(a===void 0)t=pe(this,t,s,0),o=!ye(t)||t!==this._$AH&&t!==D,o&&(this._$AH=t);else{const d=t;let c,p;for(t=a[0],c=0;c<a.length-1;c++)p=pe(this,d[n+c],s,c),p===D&&(p=this._$AH[c]),o||=!ye(p)||p!==this._$AH[c],p===l?t=l:t!==l&&(t+=(p??"")+a[c+1]),this._$AH[c]=p}o&&!i&&this.j(t)}j(t){t===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}}class Wt extends Re{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===l?void 0:t}}class qt extends Re{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==l)}}class Bt extends Re{constructor(t,s,n,i,a){super(t,s,n,i,a),this.type=5}_$AI(t,s=this){if((t=pe(this,t,s,0)??l)===D)return;const n=this._$AH,i=t===l&&n!==l||t.capture!==n.capture||t.once!==n.once||t.passive!==n.passive,a=t!==l&&(n===l||i);i&&this.element.removeEventListener(this.name,this,n),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}}class Vt{constructor(t,s,n){this.element=t,this.type=6,this._$AN=void 0,this._$AM=s,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(t){pe(this,t)}}const Gt=We.litHtmlPolyfillSupport;Gt?.(we,_e),(We.litHtmlVersions??=[]).push("3.3.3");const Yt=(e,t,s)=>{const n=s?.renderBefore??t;let i=n._$litPart$;if(i===void 0){const a=s?.renderBefore??null;n._$litPart$=i=new _e(t.insertBefore(be(),a),a,void 0,s??{})}return i._$AI(e),i};const Be=globalThis;let w=class extends de{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const s=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=Yt(s,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return D}};w._$litElement$=!0,w.finalized=!0,Be.litElementHydrateSupport?.({LitElement:w});const Kt=Be.litElementPolyfillSupport;Kt?.({LitElement:w});(Be.litElementVersions??=[]).push("4.2.2");const k=e=>(t,s)=>{s!==void 0?s.addInitializer(()=>{customElements.define(e,t)}):customElements.define(e,t)};const Jt={attribute:!0,type:String,converter:Pe,reflect:!1,hasChanged:Fe},Zt=(e=Jt,t,s)=>{const{kind:n,metadata:i}=s;let a=globalThis.litPropertyMetadata.get(i);if(a===void 0&&globalThis.litPropertyMetadata.set(i,a=new Map),n==="setter"&&((e=Object.create(e)).wrapped=!0),a.set(s.name,e),n==="accessor"){const{name:o}=s;return{set(d){const c=t.get.call(this);t.set.call(this,d),this.requestUpdate(o,c,e,!0,d)},init(d){return d!==void 0&&this.C(o,void 0,e,d),d}}}if(n==="setter"){const{name:o}=s;return function(d){const c=this[o];t.call(this,d),this.requestUpdate(o,c,e,!0,d)}}throw Error("Unsupported decorator location: "+n)};function v(e){return(t,s)=>typeof s=="object"?Zt(e,t,s):((n,i,a)=>{const o=i.hasOwnProperty(a);return i.constructor.createProperty(a,n),o?Object.getOwnPropertyDescriptor(i,a):void 0})(e,t,s)}function h(e){return v({...e,state:!0,attribute:!1})}const Qt=(e,t,s)=>(s.configurable=!0,s.enumerable=!0,Reflect.decorate&&typeof t!="object"&&Object.defineProperty(e,t,s),s);function ae(e,t){return(s,n,i)=>{const a=o=>o.renderRoot?.querySelector(e)??null;return Qt(s,n,{get(){return a(this)}})}}class x extends Error{constructor(t,s,n,i){super(n),this.status=t,this.code=s,this.detail=i,this.name="ApiError"}}async function m(e,t="GET",s){const n=await fetch(e,{method:t,headers:{"Content-Type":"application/json"},body:s===void 0?void 0:JSON.stringify(s)}),i=await n.text();let a={};if(i)try{a=JSON.parse(i)}catch{a={error:i.slice(0,200)}}if(!n.ok)throw new x(n.status,String(a.code??"Error"),String(a.error??n.statusText),a.detail?String(a.detail):void 0);return a}function fe(e){const t=Object.entries(e).filter(s=>!!s[1]);return new URLSearchParams(t).toString()}const u={info:()=>m("api/info"),theme:e=>m(`api/theme?dark=${e?1:0}`),vault:{status:()=>m("api/vault"),setPassphrase:e=>m("api/vault/passphrase","POST",{passphrase:e}),change:(e,t)=>m("api/vault/passphrase","PUT",{current:e,new:t}),remove:e=>m("api/vault/passphrase","DELETE",{passphrase:e}),unlock:e=>m("api/vault/unlock","POST",{passphrase:e}),lock:()=>m("api/vault/lock","POST")},credentials:{list:()=>m("api/credentials"),create:e=>m("api/credentials","POST",e),remove:e=>m(`api/credentials/${e}`,"DELETE"),rotate:e=>m(`api/credentials/${e}/rotate`,"POST"),setTier:(e,t)=>m(`api/credentials/${e}/tier`,"PUT",{tier:t}),test:(e,t)=>m(`api/credentials/${e}/test`,"POST",{url:t})},repos:{list:()=>m("api/repos"),add:e=>m("api/repos","POST",e),patch:(e,t)=>m(`api/repos/${e}`,"PATCH",t),remove:(e,t=!1)=>m(`api/repos/${e}?entries=${t?1:0}`,"DELETE"),refs:e=>m(`api/repos/${e}/refs`),releases:e=>m(`api/repos/${e}/releases`),refresh:e=>m(`api/repos/${e}/refresh`,"POST"),install:(e,t,s)=>m(`api/repos/${e}/install`,"POST",{ref:t,access:s}),review:(e,t)=>m(`api/repos/${e}/review${t?`?ref=${encodeURIComponent(t)}`:""}`),process:e=>m(`api/repos/${e}/process`),processes:()=>m("api/processes"),allow:(e,t)=>m(`api/repos/${e}/allow`,"POST",{allowed_by:t}),refuse:(e,t,s=!0)=>m(`api/repos/${e}/refuse`,"POST",{names:t,refused:s}),permissions:e=>m(`api/repos/${e}/permissions`),source:(e,t,s)=>m(`api/repos/${e}/source?${fe({file:t.file,package:t.package,ref:s})}`),report:(e,t,s)=>m(`api/repos/${e}/report?${fe({ref:t,finding:s})}`),ai:(e,t)=>m(`api/repos/${e}/ai?${fe({ref:t})}`),beginAi:(e,t)=>m(`api/repos/${e}/ai?${fe({ref:t})}`,"POST"),pauseAi:e=>m(`api/repos/${e}/ai/pause`,"POST"),diagnostics:(e,t)=>m(`api/repos/${e}/diagnostics?${fe({ref:t})}`),entries:e=>m(`api/repos/${e}/entries`),setAccess:(e,t)=>m(`api/repos/${e}/access`,"PUT",t),setMachine:(e,t)=>m(`api/repos/${e}/machine`,"PUT",{machine:t}),uninstall:(e,t=!1)=>m(`api/repos/${e}/uninstall`,"POST",{entries:t}),addException:(e,t,s)=>m(`api/repos/${e}/age-exceptions`,"POST",{sha:t,note:s}),removeException:(e,t)=>m(`api/repos/${e}/age-exceptions/${t}`,"DELETE")},access:()=>m("api/access"),choices:()=>m("api/access/choices"),history:()=>m("api/access/history"),permissions:()=>m("api/permissions"),ai:{settings:()=>m("api/ai"),save:e=>m("api/ai","PUT",e),models:(e,t)=>m("api/ai/models","POST",{url:e,key:t})},machines:{list:()=>m("api/machines"),pair:e=>m("api/machines","POST",e),forget:e=>m(`api/machines/${encodeURIComponent(e)}`,"DELETE")},hacs:{list:()=>m("api/hacs"),takeOver:e=>m(`api/hacs/${encodeURIComponent(e)}/take-over`,"POST")},certificates:{list:()=>m("api/certificates"),add:e=>m("api/certificates","POST",{pem:e}),remove:e=>m(`api/certificates/${e}`,"DELETE")},hosts:{scan:(e,t=22)=>m("api/hosts/scan","POST",{host:e,port:t}),trust:e=>m("api/hosts/trust","POST",{lines:e})},updates:{check:()=>m("api/updates/check","POST")},core:{restart:()=>m("api/core/restart","POST")},helper:{status:()=>m("api/helper"),install:()=>m("api/helper/install","POST")}},O=W`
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
`,T=W`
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

  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    margin-bottom: 6px;
  }
  .chips:empty {
    display: none;
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    max-width: 100%;
    padding: 3px 4px 3px 10px;
    border-radius: 999px;
    border: 1px solid var(--psm-line);
    font-size: 12px;
    overflow-wrap: anywhere;
    color: var(--psm-fg);
  }
  button.cross {
    border: 0;
    padding: 0 7px;
    font-size: 15px;
    line-height: 22px;
    color: var(--psm-muted);
  }

  .question {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 14px;
    align-items: center;
    padding: 8px 0;
    border-bottom: 1px solid var(--psm-line);
    font-size: 13px;
  }
  .question > div:first-child {
    flex: 1 1 260px;
    min-width: 0;
    overflow-wrap: anywhere;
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

  button.link {
    border: 0;
    padding: 0;
    color: var(--psm-accent);
    text-align: left;
  }
  :focus-visible {
    outline: 2px solid var(--psm-accent);
    outline-offset: 2px;
  }
  .sr {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
`,re=W`
  .pill.ask {
    background: color-mix(in srgb, var(--psm-accent) 16%, transparent);
    color: color-mix(in srgb, var(--psm-accent) 75%, var(--psm-fg));
  }
  .pill.wild {
    border: 1px solid var(--psm-bad);
    color: var(--psm-bad);
  }
  .pill.list {
    border: 1px solid var(--psm-line);
    color: var(--psm-fg);
    white-space: normal;
    border-radius: 10px;
    overflow-wrap: anywhere;
  }
  .mark {
    font-size: 11px;
    color: var(--psm-muted);
    white-space: nowrap;
  }
  .mark::before {
    content: "";
    display: inline-block;
    width: 8px;
    height: 8px;
    margin-right: 5px;
    border-radius: 50%;
    background: var(--psm-muted);
  }
  .mark.enforced::before {
    background: var(--psm-ok);
  }
  .mark.tried::before {
    background: var(--psm-accent);
  }
  .mark.guessed::before {
    background: transparent;
    border: 2px solid var(--psm-muted);
  }
  .mark.none::before {
    background: var(--psm-bad);
  }

  .group > header {
    display: flex;
    gap: 10px;
    align-items: baseline;
    padding-bottom: 4px;
  }
  .group h2 {
    font-size: 16px;
  }
  .perm {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 16px;
    padding: 12px 0;
    border-top: 1px solid var(--psm-line);
  }
  .perm > div:first-child {
    flex: 1 1 340px;
    min-width: 0;
  }
  .perm h3 {
    font-size: 14px;
  }
  .perm p {
    margin: 2px 0 0;
  }
  .perm .act {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    align-content: flex-start;
    justify-content: flex-end;
  }
  @media (max-width: 600px) {
    .perm .act {
      justify-content: flex-start;
    }
    .card {
      padding: 14px 14px;
    }
  }
  .want {
    margin-top: 8px;
    padding: 8px 10px;
    border-radius: 8px;
    background: color-mix(in srgb, var(--psm-accent) 7%, transparent);
    font-size: 13px;
    overflow-wrap: anywhere;
  }
  .want .row {
    margin-top: 6px;
  }

  .note {
    margin-top: 8px;
    padding: 8px 10px;
    border-left: 3px solid var(--psm-warn);
    background: color-mix(in srgb, var(--psm-warn) 9%, transparent);
    font-size: 13px;
  }
  .danger-box {
    margin: 0 0 12px;
    padding: 14px 18px;
    border: 2px solid var(--psm-bad);
    border-radius: var(--psm-radius);
    background: color-mix(in srgb, var(--psm-bad) 8%, var(--psm-card));
  }
  .danger-box h3 {
    color: var(--psm-bad);
    margin-bottom: 4px;
  }
  .danger-box p {
    margin: 0;
  }

  summary {
    cursor: pointer;
  }

  dialog {
    width: min(720px, calc(100vw - 24px));
    max-height: calc(100vh - 24px);
    padding: 0;
    border: 1px solid var(--psm-line);
    border-radius: var(--psm-radius);
    background: var(--psm-card);
    color: var(--psm-fg);
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.5);
  }
  dialog .in {
    display: flex;
    flex-direction: column;
    max-height: calc(100vh - 26px);
  }
  dialog .body {
    overflow: auto;
    padding: 18px 20px;
  }
  dialog footer {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    padding: 12px 20px;
    border-top: 1px solid var(--psm-line);
  }

  .seg {
    display: inline-flex;
    border: 1px solid var(--psm-line);
    border-radius: 8px;
    overflow: hidden;
  }
  .seg button {
    border: 0;
    border-radius: 0;
  }
  .seg button + button {
    border-left: 1px solid var(--psm-line);
  }
  .seg button[aria-pressed="true"] {
    background: color-mix(in srgb, var(--psm-accent) 20%, transparent);
    font-weight: 600;
  }
  .part {
    padding: 12px 0;
    border-top: 1px solid var(--psm-line);
  }
  .checks {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
    gap: 2px 14px;
  }
  .checks label {
    display: flex;
    gap: 7px;
    align-items: center;
    margin: 0;
    padding: 3px 0;
    font-size: 13px;
    color: var(--psm-fg);
    overflow-wrap: anywhere;
  }
  .checks input,
  input[type="radio"],
  input[type="checkbox"] {
    width: auto;
    flex: none;
  }
`;var Xt=Object.defineProperty,es=Object.getOwnPropertyDescriptor,j=(e,t,s,n)=>{for(var i=n>1?void 0:n?es(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Xt(t,s,i),i};let E=class extends w{constructor(){super(...arguments),this.items=[],this.busy=!1,this.error="",this.notice="",this.adding=!1,this.kind="ssh",this.importing=!1,this.copied=""}connectedCallback(){super.connectedCallback(),this.load()}async load(){try{this.items=await u.credentials.list()}catch(e){this.error=e instanceof x?e.message:String(e)}}render(){return r`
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
      ${this.items.length===0&&!this.adding?r`<div class="card"><div class="empty">No credentials yet.</div></div>`:this.items.map(e=>this.renderCredential(e))}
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
          @change=${e=>this.importing=e.target.checked}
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
    `}renderCredential(e){const t=e.tier==="protected"&&!this.status.unlocked;return r`
      <div class="card">
        <div class="row">
          <h3 class="grow">${e.label}</h3>
          <span class="pill plain">${e.kind}</span>
          <span class="pill ${e.tier==="protected"?"warn":"plain"}">${e.tier}</span>
          ${t?r`<span class="pill bad">locked</span>`:l}
        </div>

        <dl style="margin-top:10px">
          ${e.fingerprint?r`<dt>Fingerprint</dt>
                <dd class="mono">${e.fingerprint}</dd>`:l}
          ${e.username?r`<dt>Username</dt><dd>${e.username}</dd>`:l}
          <dt>Used by</dt>
          <dd>${e.repo_count} ${e.repo_count===1?"repository":"repositories"}</dd>
        </dl>

        ${e.public_key?r`
              <label style="margin-top:12px">
                <span>Public key, paste this into the deploy keys of the repository</span>
                <textarea readonly style="min-height:72px">${e.public_key}</textarea>
              </label>
              <button @click=${()=>this.copy(e)}>
                ${this.copied===e.id?"Copied":"Copy public key"}
              </button>
            `:l}

        <div class="actions">
          ${e.kind==="ssh"?r`<button ?disabled=${this.busy||t} @click=${()=>this.rotate(e)}>
                Rotate key
              </button>`:l}
          <button
            ?disabled=${this.busy||!this.status.passphrase_set||!this.status.unlocked}
            @click=${()=>this.move(e)}
            title=${this.status.passphrase_set?"":"Set a passphrase first"}
          >
            Move to ${e.tier==="protected"?"unattended":"protected"}
          </button>
          <button class="danger" ?disabled=${this.busy||e.repo_count>0} @click=${()=>this.deleteCredential(e)}>
            Delete
          </button>
        </div>
      </div>
    `}async copy(e){try{await navigator.clipboard.writeText(e.public_key??""),this.copied=e.id,setTimeout(()=>this.copied="",2e3)}catch{this.error="Clipboard access was refused, select the text manually"}}async act(e,t){this.busy=!0,this.error="",this.notice="";try{await e(),this.notice=t,await this.load(),this.dispatchEvent(new CustomEvent("credentials-changed",{bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof x?s.message:String(s)}finally{this.busy=!1}}onCreate(e){e.preventDefault();const t=new FormData(e.target),s={kind:this.kind,label:String(t.get("label")??""),tier:String(t.get("tier")??"unattended")};if(this.kind==="ssh"&&this.importing&&(s.private_key=String(t.get("private_key")??"")),this.kind==="token"){s.token=String(t.get("token")??"");const n=String(t.get("username")??"").trim();n&&(s.username=n)}this.act(async()=>{await u.credentials.create(s),this.adding=!1},"Credential created")}rotate(e){this.act(()=>u.credentials.rotate(e.id),"New key generated, update the deploy key")}move(e){const t=e.tier==="protected"?"unattended":"protected";this.act(()=>u.credentials.setTier(e.id,t),`Moved to the ${t} tier`)}deleteCredential(e){this.act(()=>u.credentials.remove(e.id),"Credential deleted")}};E.styles=[O,T];j([v({attribute:!1})],E.prototype,"status",2);j([h()],E.prototype,"items",2);j([h()],E.prototype,"busy",2);j([h()],E.prototype,"error",2);j([h()],E.prototype,"notice",2);j([h()],E.prototype,"adding",2);j([h()],E.prototype,"kind",2);j([h()],E.prototype,"importing",2);j([h()],E.prototype,"copied",2);E=j([k("psm-credentials-view")],E);const le={ATTRIBUTE:1,PROPERTY:3,BOOLEAN_ATTRIBUTE:4},ts=e=>(...t)=>({_$litDirective$:e,values:t});class ss{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,s,n){this._$Ct=t,this._$AM=s,this._$Ci=n}_$AS(t,s){return this.update(t,s)}update(t,s){return this.render(...s)}}const is=e=>e.strings===void 0,ns={},as=(e,t=ns)=>e._$AH=t;const te=ts(class extends ss{constructor(e){if(super(e),e.type!==le.PROPERTY&&e.type!==le.ATTRIBUTE&&e.type!==le.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!is(e))throw Error("`live` bindings can only contain a single expression")}render(e){return e}update(e,[t]){if(t===D||t===l)return t;const s=e.element,n=e.name;if(e.type===le.PROPERTY){if(t===s[n])return D}else if(e.type===le.BOOLEAN_ATTRIBUTE){if(!!t===s.hasAttribute(n))return D}else if(e.type===le.ATTRIBUTE&&s.getAttribute(n)===t+"")return D;return as(e),t}}),je={enforced:["Enforced","The sandbox holds it to this, whatever its code says"],tried:["Tried while running","It did this, and was refused"],guessed:["Guessed from the code","Read from its text without running it. It may be wrong, and something may be missing"],declared:["Declared by the add-on","The Supervisor holds an add-on to what it declares"],none:["Not enforced","Nothing holds it to this"]},ce=e=>r`<span class="mark ${e}" title=${je[e][1]}>${je[e][0]}</span>`,rt={allowed:["ok","Allowed"],denied:["plain","Denied"],asking:["ask","Asking"],never:["plain","Never asked"]},xt=e=>r`<span class="pill ${rt[e.state][0]}">${rt[e.state][1]}</span>`,rs={area:"area ",label:"label ",type:"all of the kind ",integration:"all of "};function Ve(e){const t=`${e.by?rs[e.by]??"":""}${e.text}`;return e.never?`never ${t}`:e.write===void 0?t:`${t} (${e.write?"change":"read"})`}function kt(e){if(e.state!=="allowed"||e.how==="none"||e.wide&&!e.kind)return l;const t=e.items.map(Ve);if(e.wide){const n=e.scope,i=n?n.ha==="all"&&n.ext==="all"?": all entities":n.ha==="all"?": all of Home Assistant's":": all of other extensions'":"",a=e.items.some(o=>o.never)||n&&n.sens.length<5;return r`<span class="pill wild" title=${t.join(", ")}>
      Everything${i}${a?", with exceptions":""}
    </span>`}if(!t.length)return l;const s=t.slice(0,3).join(", ")+(t.length>3?` and ${t.length-3} more`:"");return r`<span class="pill list" title=${t.join(", ")}>List: ${s}</span>`}function ot(e){if(!e)return"never so far";const t=(Date.now()/1e3-e)/60;return t<2?"just now":t<90?`${Math.round(t)} minutes ago`:t<2160?`${Math.round(t/60)} hours ago`:`${Math.round(t/1440)} days ago`}const lt=(e,t)=>e.permissions.find(s=>s.id===t),Ee=e=>e.how==="enforced"?e.permissions.filter(t=>t.asking.length).length:0,os=(e,t,s)=>e===1?`1 ${t}`:`${e} ${s}`;function _t(e){if(e.category==="plugin")return"A card. It runs in the browser of whoever looks at it, and can do all that they can.";if(e.category==="theme")return"Colours and the like. It does nothing by itself.";const t=e.permissions.filter(o=>o.state==="allowed");if(e.how==="declared")return t.length?"An add-on, held to the rights that it declares.":"An add-on without special rights.";if(e.how==="none")return"Runs inside Home Assistant and can do everything that Home Assistant can.";if(t.filter(o=>["configuration","commands","supervisor","core"].includes(o.id)).length)return"It has been allowed something that lets it do anything Home Assistant can.";const n=(o,d)=>{const c=lt(e,o);return c.state!=="allowed"?`${d} only its own entities`:c.scope&&c.wide&&c.scope.ha!==c.scope.ext?`${d} all entities of ${c.scope.ha==="all"?"Home Assistant":"other extensions"}`:c.wide?`${d} ${c.items.some(p=>p.never)?"all entities but some":"all entities"}`:`${d} its own entities and those on a list`},i=lt(e,"internet"),a=i.state!=="allowed"?"has no internet access":i.wide?"reaches the whole internet":`reaches ${os(i.items.length,"address","addresses")} on the internet`;return`It ${n("see","sees")}, ${n("control","controls")} and ${a}.`}const dt={ha:"none",ext:"none",rules:[],sens:[]},ls={files:[],secrets:[],storage:[],integrations:[],calls:[],actions:[],starts:[],hears:[],topics:[]};function M(e){const t=structuredClone(e??{});return{...t,permissions:t.permissions??[],devices:t.devices??[],network:{internet:t.network?.internet??"none",lan:t.network?.lan??"none",hosts:t.network?.hosts??[]},shares:{...structuredClone(ls),...t.shares},see:{...structuredClone(dt),...t.see},control:{...structuredClone(dt),...t.control}}}function ct(e,[,t,s]){return t==="entity"?e.id===s:t==="area"?e.areas.includes(s):t==="label"?e.labels.includes(s):t==="type"?s===e.type||s===`${e.type}:${e.of}`:e.whose===s}function ds(e,t){const s=e.ext?t.ext:t.ha;if(t.rules.some(i=>i[0]==="deny"&&ct(e,i)))return!1;const n=t.rules.filter(i=>i[0]==="allow"&&ct(e,i));return n.some(i=>i[1]==="entity"||i[1]==="integration")||n.length&&s!=="none"?!0:s==="all"&&(!e.sens||t.sens.includes(e.sens))}function cs(e,t,s=[]){const n=new Map(e.entities.map(a=>[a.id,a])),i=(a,o=[])=>{const d=n.get(a);return!d||o.includes(a)?!d:d.whose&&s.includes(d.whose)?!0:ds(d,t)&&d.members.every(c=>i(c,[...o,a]))};return new Set(e.entities.filter(a=>i(a.id)).map(a=>a.id))}const hs=e=>e.ha==="all"||e.ext==="all";function Ue(e){if(e.how==="guessed")return e.opens??e.name;const t=e.times&&e.times>1?`, ${e.times} times`:"";return`${e.opens??e.name}${t}`}const z=(e,t)=>e.find(s=>s.id===t),At={secret:"secrets",storage:"storage",integration:"integrations",call:"calls",action:"actions",start:"starts",hear:"hears",topic:"topics"};function Le(e,t){const s=M(e),n=(i,a)=>i.includes(a)?i:[...i,a];for(const{allowed_by:i}of t){if(i.permission&&(s.permissions=n(s.permissions,String(i.permission))),i.device&&(s.devices=n(s.devices,String(i.device))),i.network&&(s.network[i.network]="all"),i.host){s.network.hosts=n(s.network.hosts,String(i.host));const a=/^(10|127|169\.254|172\.(1[6-9]|2\d|3[01])|192\.168)\.|^f[cde]|\.(local|lan|home|internal)$/i.test(String(i.host))?"lan":"internet";s.network[a]==="none"&&(s.network[a]="listed")}if(i.file){const a=String(i.file),o=!!i.write||s.shares.files.some(d=>d.path===a&&d.write);s.shares.files=[...s.shares.files.filter(d=>d.path!==a),{path:a,write:o}]}for(const a of["see","control"]){if(!i[a])continue;const[o,...d]=String(i[a]).split(":"),c=d.length?["allow",o,d.join(":")]:["allow","entity",o];s[a].rules.some(p=>p[1]===c[1]&&p[2]===c[2])||s[a].rules.push(c),d.length&&s[a].ha==="none"&&(s[a].ha="list")}for(const[a,o]of Object.entries(At))i[a]&&i[a]!=="*"&&(s.shares[o]=n(s.shares[o],String(i[a])))}return s}var ps=Object.defineProperty,us=Object.getOwnPropertyDescriptor,q=(e,t,s,n)=>{for(var i=n>1?void 0:n?us(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&ps(t,s,i),i};const ms=[["none","None"],["list","Chosen"],["all","Everything"]],gs=[["entity","entity"],["area","area"],["label","label"],["type","kind"]],ht={scripts:[["starts","Only these scripts, scenes, automations and events","script.good_night or event:doorbell"]],secrets:[["secrets","Secrets, by their names in secrets.yaml","wifi_password"],["storage","What others have stored, by its name in .storage","core.area_registry"]],others:[["integrations","All of these extensions and integrations","mqtt"]],unreviewed:[["actions","Actions","camera.snapshot"],["calls","Functions","homeassistant.core:StateMachine.something_new"]],mqtt:[["topics","Only these topics, with + and # as MQTT has them","beeper/#"]]},He={scripts:"All scripts, scenes and automations, also those that you add later",secrets:"All of them, also those that you add later",mqtt:"All topics",internet:"The whole internet",lan:"All of your home network"},fs=/\.(bin|bmp|csv|db|flac|gif|gz|ico|jpe?g|log|mkv|mp[34]|ogg|pdf|pem|png|sqlite|tsv|txt|wav|webp|zip)$/i;let I=class extends w{constructor(){super(...arguments),this.who="",this.draft=M(null),this.by="area",this.search="",this.sure=!1,this.wrong="",this.own=[]}open(e){return this.info=e.info,this.who=e.who,this.own=e.own,this.options=e.options,this.choices=e.choices,this.draft=M(e.access),this.search=this.wrong="",this.sure=!1,this.dialog.showModal(),new Promise(t=>this.answer=t)}finish(e){this.dialog.close(),this.answer?.(e),this.answer=void 0}get strong(){return this.info?.group==="all"}render(){const e=this.info;return r`<dialog
      aria-label=${e?`${e.name}: ${this.who}`:"Permission"}
      @cancel=${t=>{t.preventDefault(),this.finish(null)}}
    >
      ${e?r`<div class="in">
            <div class="body">
              <h2>${e.name}: ${this.who}</h2>
              <p class="hint" style="margin:0 0 10px">
                ${e.what}.
                ${e.id==="see"?"What it may not see does not exist for it: no name, no history and no error.":e.id==="control"?"What it may control it can also see.":""}
              </p>
              ${e.warns?this.strong?r`<div class="danger-box"><p>${e.warns}</p></div>`:r`<div class="note">${e.warns}</div>`:l}
              ${this.renderChoice(e)}
              ${this.strong?r`<label class="inline" style="margin:14px 0 0">
                    <input
                      type="checkbox"
                      .checked=${te(this.sure)}
                      @change=${t=>this.sure=t.target.checked}
                    />
                    I trust this extension as much as Home Assistant itself
                  </label>`:l}
              ${this.wrong?r`<div class="banner bad" style="margin:12px 0 0">${this.wrong}</div>`:l}
            </div>
            <footer>
              <button class="danger" @click=${()=>this.save(!1)}>Allow none of it</button>
              <span class="grow"></span>
              <button @click=${()=>this.finish(null)}>Cancel</button>
              <button class="primary" ?disabled=${this.strong&&!this.sure} @click=${()=>this.save(!0)}>
                ${e.kind?"Save":"Allow"}
              </button>
            </footer>
          </div>`:l}
    </dialog>`}renderChoice(e){switch(e.kind){case"entities":return this.renderScope(e.id);case"hosts":return this.renderHosts(e.id);case"files":return this.renderFiles();case"devices":return r`<div class="checks" style="margin-top:12px">
          ${Object.entries(this.options.devices).map(([t,s])=>this.check(s,this.draft.devices.includes(t),n=>{this.draft.devices=Se(this.draft.devices,t,n)}))}
        </div>`;case"names":case"topics":return this.renderLists(e.id);default:return l}}check(e,t,s){return r`<label>
      <input
        type="checkbox"
        .checked=${te(t)}
        @change=${n=>{s(n.target.checked),this.requestUpdate()}}
      />
      <span>${e}</span>
    </label>`}renderLists(e){const t=this.draft.permissions.includes(e),s=ht[e].map(([n,i,a])=>this.renderList(i,this.draft.shares[n],a,this.known(n),o=>{this.draft.shares={...this.draft.shares,[n]:o}}));return He[e]?r`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${te(!t)} @change=${()=>this.setAll(e,!1)} />
        Only what is listed
      </label>
      ${t?l:s}
      <label class="inline">
        <input type="radio" name="all" .checked=${te(t)} @change=${()=>this.setAll(e,!0)} />
        ${He[e]}
      </label>
    </fieldset>`:s}setAll(e,t){this.draft.permissions=Se(this.draft.permissions,e,t),this.requestUpdate()}known(e){if(e==="starts")return(this.choices?.entities??[]).filter(t=>["script","scene","automation"].includes(t.type)).map(t=>t.id);if(e==="integrations"){const t=this.choices?.extensions.map(s=>s.id)??[];return[...new Set([...t,...this.options.names.integrations??[]])]}return this.options.names[e]??[]}renderList(e,t,s,n,i){const a=`known-${e.length}-${s.length}`,o=d=>{d.preventDefault();const c=d.currentTarget.elements.namedItem("name"),p=c.value.split(",").map(g=>g.trim()).filter(Boolean);i([...new Set([...t,...p])]),c.value="",this.requestUpdate()};return r`<div style="margin:12px 0">
      <h3 style="font-size:13px; margin-bottom:6px">${e}</h3>
      <div class="chips">
        ${t.map(d=>r`<span class="chip">${d}
            <button class="cross" aria-label="Remove ${d}" @click=${()=>{i(t.filter(c=>c!==d)),this.requestUpdate()}}>×</button></span>`)}
      </div>
      <form class="row" @submit=${o}>
        <input class="grow" name="name" list=${a} autocomplete="off" aria-label="Add to: ${e}" placeholder="for example ${s}" />
        <datalist id=${a}>${n.filter(d=>!t.includes(d)).map(d=>r`<option value=${d}></option>`)}</datalist>
        <button type="submit">Add</button>
      </form>
    </div>`}renderHosts(e){const t=this.draft.network,s=t[e],n=i=>{this.draft.network={...t,[e]:i},this.requestUpdate()};return r`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${te(s!=="all")} @change=${()=>n("listed")} />
        Only these addresses
      </label>
      ${s==="all"?l:this.renderList("Names and addresses. This list is for the internet and for your home network",t.hosts,e==="internet"?"api.vendor.test or *.vendor.test":"192.0.2.10 or nas.local",[],i=>{this.draft.network={...this.draft.network,hosts:i,[e]:"listed"}})}
      <label class="inline">
        <input type="radio" name="all" .checked=${te(s==="all")} @change=${()=>n("all")} />
        ${He[e]}
      </label>
    </fieldset>`}renderFiles(){const e=this.draft.shares.files,t=n=>{this.draft.shares={...this.draft.shares,files:n},this.requestUpdate()},s=n=>{n.preventDefault();const i=n.currentTarget,a=new FormData(i),o=String(a.get("path")??"").trim();o&&(t([...e.filter(d=>d.path!==o),{path:o,write:a.get("write")==="on"}]),i.reset())};return r`
      <p class="hint" style="margin:12px 0 6px">
        It has a folder of its own for its files, always. This is about yours: from the folder of the
        configuration, such as <code>letters</code>, or whole, such as <code>/media/clips</code>.
      </p>
      ${e.map(n=>r`<div class="row part" style="padding:8px 0">
          <code class="grow">${n.path}</code>
          <select
            style="width:auto"
            aria-label="What it may do with ${n.path}"
            @change=${i=>t(e.map(a=>a===n?{...n,write:i.target.value==="w"}:a))}
          >
            <option value="r" ?selected=${!n.write}>read</option>
            <option value="w" ?selected=${n.write}>read and change</option>
          </select>
          <button class="small" @click=${()=>t(e.filter(i=>i!==n))}>Remove</button>
          ${n.write&&!n.path.startsWith("/media")&&!n.path.startsWith("/share")&&!fs.test(n.path)?r`<div class="note" style="flex:1 0 100%; margin:0">
                Home Assistant or an add-on may do what is in there. Whoever can change it
                <b>can do anything that Home Assistant can</b>.
              </div>`:l}
        </div>`)}
      <form class="row part" @submit=${s}>
        <input class="grow" name="path" aria-label="Path" placeholder="letters or /media/clips" autocomplete="off" />
        <label class="inline" style="margin:0"><input type="checkbox" name="write" /> to change as well</label>
        <button type="submit">Add</button>
      </form>
    `}renderScope(e){const t=this.draft[e],s=this.choices;if(!s)return r`<div class="banner warn">Home Assistant did not say which entities there are.</div>`;const n=hs(t),i=cs(s,t,this.own),a=s.entities.filter(p=>!p.whose||!this.own.includes(p.whose)),o=a.filter(p=>i.has(p.id)).length,d=this.search.toLowerCase(),c=a.filter(p=>!d||`${p.id} ${p.name??""}`.toLowerCase().includes(d)).sort((p,g)=>Number(i.has(g.id))-Number(i.has(p.id))).slice(0,200);return r`
      <div class="part who" style="border:0">
        <div><b>Its own</b><div class="hint">What it brings along itself</div></div>
        <span class="pill ok">Always</span>
      </div>
      <div class="part who">
        <div>
          <b>Home Assistant's</b>
          <div class="hint">From built-in integrations, and your helpers</div>
        </div>
        ${this.sides(e,"ha")}
      </div>
      <div class="part">
        <div class="who">
          <div>
            <b>Other extensions'</b>
            <div class="hint">From everything else that was installed</div>
          </div>
          ${this.sides(e,"ext")}
        </div>
        ${t.ext==="list"?this.renderExtensions(e,t,s):l}
      </div>
      ${n?r`<div class="part">
            “Everything” includes entities that you add later. These kinds stay out unless you tick
            them:
            <div class="checks">
              ${Object.entries(this.options.kinds).map(([p,g])=>this.check(g,t.sens.includes(p),f=>this.setScope(e,{sens:Se(t.sens,p,f)})))}
            </div>
          </div>`:l}
      <div class="part">
        <b>${n?"Exceptions and additions":"By area, label, kind or entity"}</b>
        <div class="chips" style="margin:8px 0">
          ${t.rules.filter(p=>p[1]!=="integration").map(p=>r`<span class="chip" style=${p[0]==="deny"?"border-color:var(--psm-bad)":""}>
                ${p[0]==="deny"?"never ":""}${p[1]==="entity"?"":`${p[1]==="type"?"kind":p[1]} `}${this.nameOf(p)}
                <button class="cross" aria-label="Remove" @click=${()=>this.setScope(e,{rules:t.rules.filter(g=>g!==p)})}>×</button>
              </span>`)}
        </div>
        ${this.renderAddRule(e,t,s)}
        <p class="hint" style="margin:6px 0 0">
          These go for both sides, unless one is set to “None”. “Never” always wins, also over
          “Everything”. A group counts only if all that are in it do.
        </p>
      </div>
      <div class="part">
        <div class="row">
          <b class="grow">That comes to ${o} of ${a.length} entities, besides its own</b>
          <input
            type="search"
            style="width:200px"
            placeholder="Search"
            aria-label="Search entities"
            .value=${this.search}
            @input=${p=>this.search=p.target.value}
          />
        </div>
        <div class="ents" tabindex="0">
          ${c.map(p=>r`<div class=${i.has(p.id)?"":"off"}>
              <span class="pill ${i.has(p.id)?"ok":"plain"}">
                ${i.has(p.id)?e==="see"?"sees":"controls":e==="see"?"hidden":"no"}
              </span>
              <code class="grow">${p.id}</code>
              <span class="hint">${p.name??""}</span>
            </div>`)}
        </div>
      </div>
    `}setScope(e,t){this.draft={...this.draft,[e]:{...this.draft[e],...t}}}sides(e,t){const s=this.draft[e][t];return r`<span class="seg" role="group" aria-label=${t==="ha"?"Home Assistant's":"Other extensions'"}>
      ${ms.map(([n,i])=>r`<button
          aria-pressed=${s===n?"true":"false"}
          @click=${()=>{const a=this.draft[e],o=t==="ext"&&n==="none";this.setScope(e,{[t]:n,rules:o?a.rules.filter(d=>d[1]!=="integration"||d[0]==="deny"):a.rules})}}
        >${i}</button>`)}
    </span>`}renderExtensions(e,t,s){const n=a=>s.entities.filter(o=>o.whose===a).length,i=s.extensions.filter(a=>!this.own.includes(a.id)&&a.id!=="psm_reloader");return i.length?r`<div class="checks" style="margin-top:8px">
      ${i.map(a=>{const o=t.rules.some(c=>c[0]==="allow"&&c[1]==="integration"&&c[2]===a.id),d=n(a.id);return this.check(r`${a.name} <span class="hint">${d} ${d===1?"entity":"entities"}</span>`,o,c=>{const p=t.rules.filter(g=>!(g[1]==="integration"&&g[2]===a.id));this.setScope(e,{rules:c?[...p,["allow","integration",a.id]]:p})})})}
    </div>`:r`<p class="hint" style="margin:8px 0 0">There are no others.</p>`}nameOf([,e,t]){return(e==="area"?this.choices?.areas:e==="label"?this.choices?.labels:void 0)?.find(n=>n.id===t)?.name??t}renderAddRule(e,t,s){const n=this.by==="area"?s.areas:this.by==="label"?s.labels:[...new Set(s.entities.map(a=>this.by==="entity"?a.id:a.type))].sort().map(a=>({id:a,name:a})),i=a=>{const o=this.renderRoot.querySelector("#value"),d=o.value.trim(),c=n.find(f=>f.id===d||f.name===d)?.id;if(!c){this.wrong=d?`There is no ${d}`:"Choose one first";return}this.wrong="";const p=t.rules.filter(f=>!(f[1]===this.by&&f[2]===c)),g=a==="allow"&&this.by!=="entity"&&t.ha==="none"&&t.ext==="none";this.setScope(e,{rules:[...p,[a,this.by,c]],...g?{ha:"list"}:{}}),o.value=""};return r`<div class="row">
      <select style="width:auto" aria-label="By" @change=${a=>this.by=a.target.value}>
        ${gs.map(([a,o])=>r`<option value=${a} ?selected=${a===this.by}>${o}</option>`)}
      </select>
      <input id="value" class="grow" list="values" autocomplete="off" aria-label="Which" placeholder="Choose or type" />
      <datalist id="values">${n.map(a=>r`<option value=${a.name}></option>`)}</datalist>
      <button @click=${()=>i("allow")}>Allow</button>
      <button @click=${()=>i("deny")}>Never</button>
    </div>`}save(e){const t=this.info.id,s=this.draft;if(e)this.info.kind||(s.permissions=Se(s.permissions,t,!0));else{s.permissions=s.permissions.filter(n=>n!==t),(t==="see"||t==="control")&&(s[t]={ha:"none",ext:"none",rules:[],sens:[]}),t==="see"&&(s.shares.hears=[]),(t==="internet"||t==="lan")&&(s.network[t]="none"),t==="devices"&&(s.devices=[]),t==="files"&&(s.shares.files=[]);for(const[n]of ht[t]??[])s.shares[n]=[]}this.finish(s)}};I.styles=[O,T,re,W`
      .ents {
        max-height: 210px;
        overflow: auto;
        margin-top: 8px;
        border: 1px solid var(--psm-line);
        border-radius: 8px;
      }
      .ents > div {
        display: flex;
        gap: 10px;
        align-items: center;
        padding: 4px 10px;
        font-size: 13px;
      }
      .ents > div.off {
        opacity: 0.55;
      }
      .who {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        align-items: center;
        justify-content: space-between;
      }
    `];q([h()],I.prototype,"info",2);q([h()],I.prototype,"who",2);q([h()],I.prototype,"draft",2);q([h()],I.prototype,"by",2);q([h()],I.prototype,"search",2);q([h()],I.prototype,"sure",2);q([h()],I.prototype,"wrong",2);q([ae("dialog")],I.prototype,"dialog",2);I=q([k("psm-access-dialog")],I);function Se(e,t,s){const n=e.filter(i=>i!==t);return s?[...n,t]:n}var vs=Object.defineProperty,Ge=(e,t,s,n)=>{for(var i=void 0,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=o(t,s,i)||i);return i&&vs(t,s,i),i};function xe(e){return e instanceof x?`${e.message}${e.detail?` (${e.detail})`:""}`:String(e)}function St(e,t){return t.reloaded?`Installed ${e.slug} and loaded it, no restart needed`:e.category!=="integration"?`Installed ${e.slug}`:`Installed ${e.slug}. ${t.reload_note??"Restart Home Assistant to load it."}`}class J extends w{constructor(){super(...arguments),this.busy="",this.error="",this.notice=""}static{this.styles=[O,T,re]}connectedCallback(){super.connectedCallback(),this.begin()}async begin(){try{await this.load()}catch(t){this.error=xe(t)}}go(t){this.dispatchEvent(new CustomEvent("go",{detail:t,bubbles:!0,composed:!0}))}async act(t,s,n){this.busy=t,this.error=this.notice="";try{const i=await s();return this.notice=typeof n=="function"?n(i):n,await this.load(),i}catch(i){const a=xe(i);await this.load().catch(()=>{}),this.error=a;return}finally{this.busy=""}}renderSaid(){return r`
      ${this.error?r`<div class="banner bad" role="alert">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok" role="status">${this.notice}</div>`:l}
    `}}Ge([h()],J.prototype,"busy");Ge([h()],J.prototype,"error");Ge([h()],J.prototype,"notice");var $s=Object.defineProperty,bs=Object.getOwnPropertyDescriptor,_=(e,t,s,n)=>{for(var i=n>1?void 0:n?bs(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&$s(t,s,i),i};const pt=400,X=1600;function he(e){const t=e.line?`:${e.line}${e.column&&e.column>1?`:${e.column}`:""}`:"";return`${e.package?`${e.package}, `:""}${e.file}${t}`}const ys=e=>/\.(py|m?js|html?|json|ya?ml|css|svg|toml|txt|ts)$/i.test(e.file);function Ye(e,t){return e?.length?r`<div class="row" style="gap:4px 12px; margin-top:4px">
    ${[...new Map(e.map(s=>[he(s),s])).values()].map(s=>ys(s)?r`<button class="link mono" title=${s.why??"Show this line"} @click=${()=>t(s)}>
            ${he(s)}
          </button>`:r`<span class="mono hint">${he(s)}</span>`)}
  </div>`:l}let S=class extends w{constructor(){super(...arguments),this.heading="",this.lines=[],this.report="",this.isPrivate=!1,this.error="",this.said="",this.whole=!1,this.notes=new Map}async show(e,t,s){this.begin(he(t)),this.place=t;try{this.lines=(await u.repos.source(e,t,s)).text.split(/\r?\n/),this.annotate(e,t,s)}catch(n){this.error=n instanceof x?n.message:String(n)}await this.updateComplete,this.renderRoot.querySelector(".here mark, .here")?.scrollIntoView({block:"center"})}async annotate(e,t,s){const n=await u.repos.diagnostics(e,s).catch(()=>{}),i=new Map;for(const a of n?.diagnostics??[]){if(a.data.file!==t.file||(a.data.package??null)!==(t.package??null))continue;const o=a.range.start.line+1;i.set(o,[...i.get(o)??[],a])}this.notes=i}async ask(e,t,s){this.begin(`${s?"One finding":"The whole report"}, for somebody else to look into`);try{const{text:n,private:i}=await u.repos.report(e,t,s);this.report=n,this.isPrivate=i,await this.updateComplete,await this.copy()}catch(n){this.error=n instanceof x?n.message:String(n)}}begin(e){this.heading=e,this.place=void 0,this.lines=[],this.report=this.error=this.said="",this.whole=!1,this.notes=new Map,this.dialog.showModal()}async copy(){const e=this.renderRoot.querySelector("textarea");try{await navigator.clipboard.writeText(this.report),this.said="Copied. Paste it into any AI, or send it to somebody."}catch{e?.select(),this.said=document.execCommand("copy")?"Copied. Paste it into any AI, or send it to somebody.":"Your browser did not allow copying. The text is selected: press Ctrl+C."}}download(){const e=document.createElement("a");e.href=URL.createObjectURL(new Blob([this.report],{type:"text/markdown"})),e.download="extension-review.md",e.click(),URL.revokeObjectURL(e.href)}render(){return r`<dialog aria-label=${this.heading}>
      <div class="in" style=${this.report?"":"height:calc(100vh - 26px)"}>
        <div class="body" style="flex:none; padding-bottom:12px">
          <h2 style="overflow-wrap:anywhere">${this.heading}</h2>
          ${this.place?.why?r`<p class="hint" style="margin:0">${this.place.why}</p>`:l}
          ${this.error?r`<div class="banner bad" style="margin:8px 0 0">${this.error}</div>`:l}
          ${this.report?this.renderReport():l}
        </div>
        ${this.lines.length?r`<pre class="code" tabindex="0">${this.renderLines()}</pre>`:l}
        <footer>
          ${this.report?r`<button class="primary" @click=${this.copy}>Copy</button>
                <button @click=${this.download}>Download</button>`:l}
          <span class="grow"></span>
          <button @click=${()=>this.dialog.close()}>Close</button>
        </footer>
      </div>
    </dialog>`}renderReport(){return r`
      ${this.said?r`<div class="banner ok" style="margin:8px 0 0">${this.said}</div>`:l}
      ${this.isPrivate?r`<div class="note">
            This has lines of a private repository in it. Whoever you give it to can read them.
          </div>`:l}
      <textarea readonly aria-label="Report" style="margin-top:10px" .value=${this.report}></textarea>
    `}renderLines(){const e=this.place?.line??1,t=this.whole?1:Math.max(e-pt,1),s=this.whole?this.lines.length:Math.min(e+pt,this.lines.length),n=t>1||s<this.lines.length?r`<div class="line"><b></b><span>
            <button class="small" @click=${()=>this.whole=!0}>Show all ${this.lines.length} lines</button>
          </span></div>`:l;return r`${n}${this.lines.slice(t-1,s).map((i,a)=>{const o=t+a,d=o===this.place?.line;return r`<div class="line ${d?"here":""}"><b>${o}</b><span>${d?this.renderHere(i):i.length>X?`${i.slice(0,300)}…`:i}${this.notes.get(o)?.map(c=>r`<div class="said of-${c.source}">
          ${c.source==="ai"?r`<b>An AI:</b> `:l}${c.message}${c.data.details?r`<span class="hint"> ${c.data.details}</span>`:l}
        </div>`)}</span></div>`})}`}renderHere(e){const t=(this.place?.column??0)-1;if(t<0)return e.length>X?`${e.slice(0,X)}…`:e;const s=/^[\w$]+|^[^\w\s]/.exec(e.slice(t))?.[0]??e.slice(t,t+1),n=e.length>X?Math.max(t-X/2,0):0,i=e.length>X?t+X/2:e.length;return r`${n?"…":""}${e.slice(n,t)}<mark>${s}</mark>${e.slice(t+s.length,i)}${i<e.length?"…":""}`}};S.styles=[O,T,re,W`
      dialog {
        width: min(1100px, calc(100vw - 24px));
      }
      pre {
        margin: 0;
        font: 12px/1.6 ui-monospace, "Cascadia Code", Consolas, monospace;
        tab-size: 4;
      }
      .code {
        overflow: auto;
        flex: 1;
        min-height: 200px;
        border-top: 1px solid var(--psm-line);
      }
      .line {
        display: flex;
        padding-right: 16px;
      }
      .line > b {
        flex: 0 0 64px;
        padding-right: 14px;
        text-align: right;
        font-weight: 400;
        color: var(--psm-muted);
        user-select: none;
      }
      .line > span {
        flex: 1;
        min-width: 0;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .line.here {
        background: color-mix(in srgb, var(--psm-warn) 18%, transparent);
      }
      .said {
        margin: 2px 0 6px;
        padding: 4px 10px;
        border-left: 3px solid var(--psm-warn);
        background: color-mix(in srgb, var(--psm-warn) 10%, transparent);
        font: 13px/1.5 inherit;
        font-family: var(--psm-font, system-ui, sans-serif);
        white-space: normal;
      }
      .said.of-ai {
        border-color: var(--psm-accent);
        background: color-mix(in srgb, var(--psm-accent) 10%, transparent);
      }
      mark {
        background: var(--psm-warn);
        color: #000;
      }
      textarea {
        min-height: 46vh;
      }
    `];_([h()],S.prototype,"heading",2);_([h()],S.prototype,"place",2);_([h()],S.prototype,"lines",2);_([h()],S.prototype,"report",2);_([h()],S.prototype,"isPrivate",2);_([h()],S.prototype,"error",2);_([h()],S.prototype,"said",2);_([h()],S.prototype,"whole",2);_([h()],S.prototype,"notes",2);_([ae("dialog")],S.prototype,"dialog",2);S=_([k("psm-code")],S);const De=new Set(["sign-in","psm","hidden-text","talks-to-ai","obfuscated","starts-with-python","past-its-permissions","changes-code","runs-text","loads-code","opens-doors","listens-in","tried-protected"]);let ke=class extends w{constructor(){super(...arguments),this.flags=[],this.fresh=!1}tell(e,t){this.dispatchEvent(new CustomEvent(e,{detail:t,bubbles:!0,composed:!0}))}render(){const e=this.flags.map(s=>({...s,places:s.places.filter(n=>!n.package)})).filter(s=>s.places.length||s.tried),t=new Map;for(const s of this.flags)for(const n of s.places){if(!n.package)continue;const i=t.get(n.package)??[],a=i.find(o=>o.name===s.name);a?a.places.push(n):i.push({...s,places:[n]}),t.set(n.package,i)}return r`
      ${e.map(s=>this.renderFlag(s))}
      ${t.size?r`<details style="margin-top:10px">
            <summary>
              <b>In the Python packages that come along: ${t.size===1?"1 package":`${t.size} packages`}</b>
            </summary>
            <p class="hint">
              Libraries do more of this for good reasons. They run with the same rights as the extension.
            </p>
            ${[...t].map(([s,n])=>r`<details class="part">
                <summary>
                  ${s}
                  <span class="hint">
                    ${n.length===1?"1 thing":`${n.length} things`}${n.some(i=>De.has(i.name))?", look at this":""}
                  </span>
                </summary>
                ${n.map(i=>this.renderFlag(i))}
              </details>`)}
          </details>`:l}
    `}renderFlag(e){return r`<div class="perm">
      <div>
        <h3>${e.means}</h3>
        ${e.tried?r`<details>
              <summary class="hint">${e.count===1?"Once":`${e.count} times`}</summary>
              ${e.examples?.map(t=>r`<div class="mono hint">${t}</div>`)}
            </details>`:Ye(e.places,t=>this.tell("show-code",t))}
      </div>
      <div class="act">
        ${e.tried?r`<span class="mark tried">Tried while running</span>`:r`<span class="mark guessed">Guessed from the code</span>`}
        ${this.fresh?r`<span class="pill ask">New</span>`:l}
        <span class="pill ${De.has(e.name)?"bad":"plain"}">
          ${De.has(e.name)?"Look at this":"Worth knowing"}
        </span>
        ${e.tried?l:r`<button class="small" @click=${()=>this.tell("ask-somebody",`flag:${e.name}`)}>
              Copy for an AI
            </button>`}
      </div>
    </div>`}};ke.styles=[O,T,re];_([v({attribute:!1})],ke.prototype,"flags",2);_([v({attribute:!1})],ke.prototype,"fresh",2);ke=_([k("psm-flags")],ke);var ws=Object.defineProperty,xs=Object.getOwnPropertyDescriptor,R=(e,t,s,n)=>{for(var i=n>1?void 0:n?xs(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&ws(t,s,i),i};const ks=1500,_s={1:["bad","Serious, it says"],2:["warn","Look at this"],3:["plain","Worth knowing"],4:["plain","Worth knowing"]},As={yes:"",partly:"It is not quite sure.",no:"It says that this is a guess."},Ss={"talks-to-ai":"has text in it that is meant for an AI","hidden-text":"has text in it that cannot be seen",probe:"made the AI overlook something that was put there as a test"},$e=e=>({file:e.data.file,line:e.range.start.line+1,column:e.range.start.character?e.range.start.character+1:null,why:e.message,package:e.data.package}),Cs={"sends-out":["internet"],network:["lan"],controls:["control"],credentials:["files","secrets"],"runs-code":["commands"]};function Ct(e,t,s,n){const i=o=>s.some(d=>{const c=$e(o);return d.file===c.file&&(d.package??null)===c.package&&d.line!==null&&d.line>=c.line-1&&d.line<=Math.max(o.range.end.line,c.line)+1}),a=e.filter(o=>o.severity<3&&(Cs[o.code]?.includes(t)||i(o))).slice(0,3);return a.length?r`<div class="want">
    <span class="mark guessed">An AI's guess</span>
    ${a.map(o=>r`<div style="margin-top:4px" title=${o.data.details??""}>
        ${o.message}
        <button class="link mono" @click=${()=>n($e(o))}>${he($e(o))}</button>
      </div>`)}
  </div>`:l}let G=class extends w{constructor(){super(...arguments),this.rid="",this.ref="",this.error=""}connectedCallback(){super.connectedCallback(),this.load(!0)}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this.timer)}get state_(){return this.about?.progress?.state}async load(e=!1){window.clearTimeout(this.timer);try{if(this.settings??=await u.ai.settings(),!this.settings.url)return;this.about=await u.repos.ai(this.rid,this.ref),this.tell("ai-said",this.about.findings);const s=!this.about.progress&&this.about.looked_at<this.about.units;if(e&&this.settings.always&&s&&this.settings.can)return void this.begin();this.error=""}catch(s){this.error=s instanceof x?s.message:String(s)}(this.state_==="running"||this.state_==="waiting")&&this.isConnected&&(this.timer=window.setTimeout(()=>{this.load()},ks))}async begin(){this.error="";try{await u.repos.beginAi(this.rid,this.ref)}catch(e){this.error=e instanceof x?e.message:String(e);return}await this.load()}async pause(){await u.repos.pauseAi(this.rid).catch(()=>{}),await this.load()}render(){const{settings:e,about:t}=this;if(!e)return l;if(!e.url)return r`<p class="hint" style="margin:0 2px 16px">
        A language model can read the code as well and say what it notices. Name a server for that on
        the Settings tab.
      </p>`;const s=this.state_==="running"||this.state_==="waiting",n=!!t&&t.units>0&&t.looked_at>=t.units;return r`<section class="card group">
      <header>
        <h2 class="grow">What an AI says about it</h2>
        ${s?r`<button class="small" @click=${this.pause}>Pause</button>`:t&&!n&&t.units?r`<button class="small" ?disabled=${!e.can} @click=${this.begin}>
                ${this.state_==="paused"||t.looked_at?"Go on":"Have it read the code"}
              </button>`:l}
      </header>
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${e.can?l:r`<div class="banner warn">Node.js is missing here, which this needs.</div>`}
      ${t?this.renderProgress(t,s):l}
      ${t?.looked_at||t?.progress?.missed.length?this.renderWorth(t):l}
      ${t?.findings.map(i=>this.renderOne(i))}
      ${t?.looked_at?this.renderFiles(t):l}
    </section>`}renderProgress(e,t){const s=e.progress;if(s?.state==="failed")return r`<div class="banner bad">It stopped: ${s.why}</div>`;if(!t&&this.state_!=="paused")return e.looked_at?l:r`<p class="hint">
            ${e.units?r`${this.settings.model} would read ${e.units===1?"one piece":`${e.units} pieces`}
                  of code, ${e.lines} lines. The code goes to ${new URL(this.settings.url).host} for that.`:"There is no code in it to read."}
          </p>`;const n=s.units?Math.round(s.done/s.units*100):0;return r`<div style="margin:4px 0 12px">
      <div
        class="bar" role="progressbar" aria-label="Reading the code"
        aria-valuemin="0" aria-valuemax="100" aria-valuenow=${n}
      ><div style="width:${n}%"></div></div>
      <p class="hint" style="margin:6px 0 0" role="status">
        ${s.state==="paused"?`Paused after ${s.done} of ${s.units}.`:s.state==="waiting"?"Waiting for another review to end.":r`${s.done} of ${s.units||"…"} read.
                ${s.now.length?r`Now: <span class="mono">${s.now.join(", ")}</span>.`:l}
                ${s.findings?`${s.findings} noted so far.`:l}`}
      </p>
    </div>`}renderWorth(e){const t=e.files.filter(s=>s.doubts.length);return r`
      <p class="hint" style="margin:0 0 8px">
        It has read ${e.seen} of ${e.lines} lines${e.looked_at<e.units?`, ${e.looked_at} of ${e.units} pieces,`:""}
        and ${e.findings.length?`reports ${e.findings.length===1?"one thing":`${e.findings.length} things`}`:"has nothing to report"}.
        An AI can be wrong in both directions, and code can be written to mislead it. So nothing that it
        says takes anything back of what was found without it, and nothing here says that the code is safe.
      </p>
      ${t.length?r`<div class="banner bad">
            Do not rely on what it says about ${t.length===1?"this file":"these files"}:
            <ul style="margin:4px 0 0; padding-left:18px">
              ${t.map(s=>r`<li><span class="mono">${s.file}</span> ${s.doubts.map(n=>Ss[n]??n).join(", and ")}</li>`)}
            </ul>
          </div>`:l}
      ${e.progress?.missed.length?r`<div class="banner warn">
            It has said nothing about ${e.progress.missed.map((s,n)=>r`${n?", ":""}<span class="mono" title=${s.why}>${s.file}</span>`)}: ${e.progress.missed[0].why}
          </div>`:l}
      ${e.unread.length?r`<p class="hint">Cannot be read by it: ${e.unread.join(", ")}.</p>`:l}
    `}renderOne(e){const[t,s]=_s[e.severity];return r`<div class="perm">
      <div>
        <h3>${e.message}</h3>
        <p>${e.data.details} ${e.data.sure?As[e.data.sure]:l}</p>
        ${e.data.about_means?r`<p class="hint">About what was found without it: ${e.data.about_means}</p>`:l}
        <button class="link mono" @click=${()=>this.tell("show-code",$e(e))}>
          ${he($e(e))}
        </button>
      </div>
      <div class="act">
        <span class="mark guessed" title="It may be wrong">An AI's guess</span>
        <span class="pill ${t}">${s}</span>
      </div>
    </div>`}renderFiles(e){return r`<details style="margin-top:10px">
      <summary>What it says about each file</summary>
      ${e.files.map(t=>r`<div class="part">
          <span class="mono">${t.file}</span>
          <div>${t.summary}</div>
          ${t.unsure?r`<div class="hint">It could not tell: ${t.unsure}</div>`:l}
        </div>`)}
    </details>`}tell(e,t){this.dispatchEvent(new CustomEvent(e,{detail:t,bubbles:!0,composed:!0}))}};G.styles=[O,T,re,W`
      .bar {
        height: 8px;
        border-radius: 4px;
        background: var(--psm-line);
        overflow: hidden;
      }
      .bar > div {
        height: 100%;
        background: var(--psm-accent);
        transition: width 0.4s;
      }
    `];R([v()],G.prototype,"rid",2);R([v()],G.prototype,"ref",2);R([h()],G.prototype,"settings",2);R([h()],G.prototype,"about",2);R([h()],G.prototype,"error",2);G=R([k("psm-ai")],G);let Y=class extends w{constructor(){super(...arguments),this.models=[],this.busy=!1,this.error="",this.notice=""}connectedCallback(){super.connectedCallback(),u.ai.settings().then(e=>this.kept=e).catch(()=>{})}render(){const e=this.kept;if(!e)return l;const t=e.thinking===null?"":e.thinking?"on":"off";return r`<div class="card">
      <h2>An AI that reads the code</h2>
      <p class="hint">
        A language model can read the code of an extension before you install it, and say what it
        notices. It gets nothing but a way to read that code: it can change nothing, start nothing and
        look nothing up, and what it says approves nothing and takes nothing back. Any server works that
        speaks as OpenAI's does (<span class="mono">/v1/chat/completions</span>), also one of your own.
        The code goes to that server, also the code of your private repositories.
      </p>
      ${e.can?l:r`<div class="banner warn">
            This needs Node.js 22.19 or newer, which is not there. The app for Home Assistant brings it along.
          </div>`}
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok">${this.notice}</div>`:l}
      <form @submit=${this.onSave}>
        <label>
          <span>Address</span>
          <input
            name="url" type="url" required autocomplete="off" spellcheck="false"
            placeholder="https://ai.example.com/v1" .value=${e.url??""}
          />
        </label>
        <div class="grid2">
          <label>
            <span>Key${e.has_key?" (one is kept; leave this empty to keep it)":", if it needs one"}</span>
            <input name="key" type="password" autocomplete="off" />
          </label>
          <label>
            <span>Model</span>
            ${this.models.length?r`<select name="model">
                  ${this.models.map(s=>r`<option ?selected=${s===e.model}>${s}</option>`)}
                </select>`:r`<input
                  name="model" autocomplete="off" spellcheck="false"
                  placeholder="the first that it serves" .value=${e.model??""}
                />`}
          </label>
        </div>
        <label>
          <span>Thinking before it answers</span>
          <select name="thinking">
            <option value="" ?selected=${t===""}>As the server has it</option>
            <option value="off" ?selected=${t==="off"}>Off, which is faster</option>
            <option value="on" ?selected=${t==="on"}>On</option>
          </select>
        </label>
        <label class="inline" style="margin:4px 0 0">
          <input name="always" type="checkbox" .checked=${e.always} />
          <span>Read everything that I am about to install, and every update that is found, without being asked</span>
        </label>
        <p class="hint" style="margin:2px 0 12px 24px">
          Automatic updates then wait until they have been read, and for you if something serious is
          noted, if a part could not be read, or if the server does not answer.
        </p>
        <div class="actions">
          <button class="primary" type="submit" ?disabled=${this.busy}>
            ${this.busy?"Asking the server…":"Save"}
          </button>
          <button type="button" ?disabled=${this.busy} @click=${this.onModels}>What does it serve?</button>
          ${e.url?r`<button type="button" class="danger" ?disabled=${this.busy} @click=${this.onForget}>Forget it</button>`:l}
        </div>
      </form>
    </div>`}get form(){return new FormData(this.renderRoot.querySelector("form"))}async does(e){this.busy=!0,this.error=this.notice="";try{await e()}catch(t){this.error=t instanceof x?t.message:String(t)}this.busy=!1}onModels(){const{form:e}=this;this.does(async()=>{const t=await u.ai.models(String(e.get("url")),String(e.get("key")));this.models=t.models,this.kept={...this.kept,url:String(e.get("url"))},this.notice=t.models.length?`It serves ${t.models.join(", ")}.`:"It serves nothing."})}onSave(e){e.preventDefault();const{form:t}=this,s=String(t.get("key")),n=String(t.get("thinking"));this.does(async()=>{this.kept=await u.ai.save({url:t.get("url"),model:t.get("model"),thinking:n?n==="on":null,always:t.has("always"),...s?{key:s}:{}}),this.notice=`Saved. ${this.kept.model} will be asked.`})}onForget(){this.does(async()=>{this.kept=await u.ai.save({url:""}),this.models=[]})}};Y.styles=[O,T];R([h()],Y.prototype,"kept",2);R([h()],Y.prototype,"models",2);R([h()],Y.prototype,"busy",2);R([h()],Y.prototype,"error",2);R([h()],Y.prototype,"notice",2);Y=R([k("psm-ai-settings")],Y);var Es=Object.defineProperty,Ps=Object.getOwnPropertyDescriptor,ue=(e,t,s,n)=>{for(var i=n>1?void 0:n?Ps(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Es(t,s,i),i};const ut=7;function Os(e){return e.ref_kind==="branch"?`rolling, branch ${e.pinned_ref??"default"}`:e.pinned?`pinned to ${e.pinned_label??e.pinned_ref}`:"newest tag"}function ee(e){if(!e)return"unknown";const t=new Date(e);return Number.isNaN(t.getTime())?e:t.toLocaleString(void 0,{dateStyle:"medium",timeStyle:"short"})}function Ts(e){return e==null?"not seen":e<1/24?"under an hour":e<2?`${Math.floor(e*24)} hours`:`${e.toFixed(1)} days`}function mt(e,t){return!!e.min_age_days&&t.eligible===!1&&!t.exempt}function gt(e){const t=(e.replace(/^[vV]+/,"").match(/\d+/g)??[]).slice(0,4).map(Number);for(;t.length<4;)t.push(0);const s=/[-+._](alpha|beta|rc|dev|pre|snapshot)/i.test(e)?0:1;return[/^[vV]?\d/.test(e)?1:0,...t,s]}function Ne(e,t){if(e.kind!==t.kind)return e.kind==="tag"?-1:1;if(e.kind==="tag"){const s=gt(e.name),n=gt(t.name);for(let i=0;i<s.length;i++)if(s[i]!==n[i])return n[i]-s[i];return t.name.localeCompare(e.name)}return(t.since??t.first_seen??"").localeCompare(e.since??e.first_seen??"")}let ne=class extends J{constructor(){super(...arguments),this.credentials=[],this.refs=[],this.exceptionDraft=""}async load(){this.refs=await u.repos.refs(this.repo.id),this.dispatchEvent(new CustomEvent("changed",{bubbles:!0,composed:!0}))}render(){const e=this.repo,t=this.busy!=="";return r`
      ${this.renderSaid()} ${this.leaving?this.renderLeaving(e,this.leaving):l}
      ${this.renderDetails(e)}
      <div class="card">
        <div class="row">
          <span class="hint grow">Last checked ${ee(e.last_checked)}</span>
          <button ?disabled=${t} @click=${()=>this.refresh(e)}>Check for an update</button>
          ${e.installed?r`<button ?disabled=${t} @click=${()=>this.leave(e,!1)}>Uninstall</button>`:l}
          <button class="danger" ?disabled=${t} @click=${()=>this.leave(e,!0)}>Remove</button>
        </div>
      </div>
    `}renderDetails(e){const t=this.refs,s=t.filter(i=>i.kind==="branch"),n=e.ref_kind==="branch";return r`
      <div class="card">
        <dl>
          <dt>URL</dt><dd class="mono">${e.url}</dd>
          <dt>Tracking</dt><dd>${Os(e)}</dd>
          <dt>Installed ref</dt><dd class="mono">${e.installed_ref?.slice(0,12)??"none"}</dd>
          <dt>Last checked</dt><dd>${e.last_checked??"never"}</dd>
        </dl>

        <h4>Source</h4>
        <div class="grid2">
          <label>
            <span>Credential</span>
            <select @change=${i=>this.patch(e,{credential_id:i.target.value})}>
              <option value="" ?selected=${!e.credential_id}>none</option>
              ${this.credentials.map(i=>r`<option value=${i.id} ?selected=${i.id===e.credential_id}>
                  ${i.label}
                </option>`)}
            </select>
          </label>

          <label>
            <span>Release channel</span>
            <select
              @change=${i=>this.patch(e,{ref_kind:i.target.value,clear_pin:!0})}
            >
              <option value="tag" ?selected=${!n}>newest tag</option>
              <option value="branch" ?selected=${n}>rolling, follow a branch</option>
            </select>
          </label>
        </div>

        <h4>Version</h4>
        <div class="grid2">
          ${n?r`<label>
                <span>Branch to follow</span>
                <select
                  @change=${i=>this.patch(e,{pinned_ref:i.target.value})}
                >
                  <option value="">default branch</option>
                  ${s.map(i=>r`<option value=${i.name} ?selected=${i.name===e.pinned_ref}>
                      ${i.name}
                    </option>`)}
                </select>
              </label>`:r`<label>
                <span>Pin to a tag</span>
                <select
                  @change=${i=>{const a=i.target.value;this.patch(e,a?{pinned_ref:a}:{clear_pin:!0})}}
                >
                  <option value="" ?selected=${!e.pinned_ref}>track the newest</option>
                  ${e.pinned_ref&&!t.some(i=>i.kind==="tag"&&i.name===e.pinned_ref)?r`<option value=${e.pinned_ref} selected>
                        ${e.pinned_label??e.pinned_ref}
                      </option>`:l}
                  ${[...t].filter(i=>i.kind==="tag").sort(Ne).map(i=>r`<option value=${i.name} ?selected=${i.name===e.pinned_ref}>
                        ${i.name}${mt(e,i)?` (held until ${ee(i.eligible_at)})`:""}
                      </option>`)}
                </select>
              </label>`}

          <label>
            <span>Install a specific ref now</span>
            <select @change=${i=>{const a=i.target.value;a&&this.go({page:"review",id:e.id,ref:a})}}>
              <option value="">choose a ref…</option>
              ${[...t].sort(Ne).map(i=>r`<option value=${i.name}>
                  ${i.name} (${i.kind}${mt(e,i)?`, held until ${ee(i.eligible_at)}`:""})
                </option>`)}
            </select>
          </label>
        </div>

        ${n?r`<p class="hint" style="margin:0">
              A rolling repository updates whenever the branch moves, so the version shown is
              the branch and its head commit.
            </p>`:r`<form @submit=${i=>this.pinCommit(i,e)}>
              <label>
                <span>Or pin an exact commit</span>
                <div class="row" style="flex-wrap:nowrap">
                  <input class="grow mono" name="sha" placeholder="commit hash" autocomplete="off" />
                  <button type="submit" ?disabled=${this.busy!==""}>Pin</button>
                </div>
              </label>
            </form>`}
        ${e.pinned?r`<p class="hint" style="margin:0">
              Pinned to ${e.pinned_label??e.pinned_ref}. Automatic updates leave a pin
              alone; newer releases are still reported. Choose "track the newest" to move on.
            </p>`:l}

        <h4>Updates</h4>
        <label class="inline">
          <input
            type="checkbox"
            .checked=${e.auto_update}
            @change=${i=>this.patch(e,{auto_update:i.target.checked})}
          />
          Install updates automatically${e.pinned?" (not while pinned)":""}
        </label>
        ${e.category==="integration"?r`<label class="inline">
              <input
                type="checkbox"
                .checked=${e.hot_reload}
                @change=${i=>this.patch(e,{hot_reload:i.target.checked})}
              />
              Apply updates without restarting Home
              Assistant${e.isolation_active?"":", if the repository supports it"}
            </label>`:l}

        ${this.renderMinAge(e)} ${this.renderRefs(e,t)}
      </div>
    `}renderMinAge(e){const t=!!e.min_age_days;return r`
      <h4>Minimum release age</h4>
      <label class="inline">
        <input
          type="checkbox"
          .checked=${t}
          @change=${s=>this.patch(e,{min_age_days:s.target.checked?ut:null})}
        />
        Only install releases public for at least
        <input
          type="number"
          min="1"
          max="3650"
          style="width:5em; padding:4px 8px"
          .value=${String(e.min_age_days??ut)}
          ?disabled=${!t}
          @change=${s=>{const n=Number.parseInt(s.target.value,10);n>0&&this.patch(e,{min_age_days:n})}}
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
      ${t||e.age_exceptions.length?this.renderExceptions(e):l}
    `}renderExceptions(e){return r`
      <h4>Exceptions</h4>
      ${e.age_exceptions.length?r`<div class="scroll"><table class="list">
            <tr><th>Commit</th><th>Note</th><th>Added</th><th></th></tr>
            ${e.age_exceptions.map(t=>r`<tr>
                <td class="mono" title=${t.sha}>${t.sha.slice(0,12)}</td>
                <td>${t.note??""}</td>
                <td>${ee(t.added_at)}</td>
                <td style="text-align:right">
                  <button class="small" @click=${()=>this.removeException(e,t.sha)}>
                    Remove
                  </button>
                </td>
              </tr>`)}
          </table></div>`:r`<p class="hint" style="margin:0 0 6px">
            None. An exception lets one exact commit in early, for an urgent fix.
          </p>`}
      <form class="row" style="margin-top:8px" @submit=${t=>this.addException(t,e)}>
        <input
          class="grow mono"
          name="sha"
          placeholder="full 40 character commit hash"
          autocomplete="off"
          .value=${this.exceptionDraft}
        />
        <input class="grow" name="note" placeholder="why, e.g. urgent security fix" />
        <button type="submit" ?disabled=${this.busy!==""}>Add exception</button>
      </form>
    `}renderRefs(e,t){if(!t.length)return l;const s=!!e.min_age_days;return r`
      <h4>Branches and tags</h4>
      <div class="scroll">
        <table class="list">
          <tr>
            <th>Ref</th><th>Commit</th><th>Public for</th>${s?r`<th>Minimum age</th>`:l}
          </tr>
          ${[...t].sort(Ne).map(n=>r`<tr>
              <td>${n.name} <span class="hint">${n.kind}</span></td>
              <td class="mono" style="white-space:nowrap" title=${n.sha}>${n.sha.slice(0,7)}</td>
              <td
                title=${n.source==="release"?`released ${ee(n.published_at)}`:`first seen ${ee(n.first_seen)}`}
              >
                ${Ts(n.age_days)}${n.source==="release"?" (release)":""}
              </td>
              ${s?r`<td>
                    ${n.exempt?r`<span class="pill ok">exception</span>`:n.eligible?r`<span class="pill ok">old enough</span>`:r`<div class="row" style="gap:6px">
                            <span class="pill warn">until ${ee(n.eligible_at)}</span>
                            <button
                              class="small"
                              title="Fill in the exception form with this commit"
                              @click=${()=>this.exceptionDraft=n.sha}
                            >
                              Allow early…
                            </button>
                          </div>`}
                  </td>`:l}
            </tr>`)}
        </table>
      </div>
    `}refresh(e){this.act(e.id,()=>u.repos.refresh(e.id),`Checked ${e.slug}`)}async leave(e,t){if(e.category==="integration"&&e.installed){this.busy=e.id,this.error=this.notice="";try{const s=await u.repos.entries(e.id);if(s.entries.length){this.leaving={forget:t,found:s};return}}catch(s){this.error=`What is set up for ${e.slug} could not be found out, and nothing was removed: ${xe(s)}`;return}finally{this.busy=""}}this.leaveNow(e,t,!1)}leaveNow(e,t,s){this.act(e.id,async()=>{const{modified:n}=t?await u.repos.remove(e.id,s):await u.repos.uninstall(e.id,s);if(n.length)throw new x(409,"Modified",`Locally modified files were left alone: ${n.join(", ")}`);this.leaving=void 0,t&&this.go({page:"list"})},`${t?"Removed":"Uninstalled"} ${e.slug}`)}renderLeaving(e,{forget:t,found:s}){const n=this.busy!=="",i=s.entries.map(a=>`${a.title}${a.entities?` (${a.entities} ${a.entities===1?"entity":"entities"})`:""}`);return r`
      <div class="card">
        <h3>${t?"Remove":"Uninstall"} ${e.slug}</h3>
        <p class="hint" style="margin:4px 0 0">It is set up in Home Assistant as ${i.join(", ")}.</p>
        <div class="grid2" style="margin-top:12px; gap:16px">
          <div>
            <h4 style="margin-top:0">Remove the code only</h4>
            <p class="hint" style="margin:0 0 10px">
              Settings, keys and passwords stay in Home Assistant, and so do its entities, which
              show as unavailable until it is installed again. It then goes on where it was.
            </p>
            <button class="primary" ?disabled=${n} @click=${()=>this.leaveNow(e,t,!1)}>
              Remove the code
            </button>
          </div>
          <div>
            <h4 style="margin-top:0">Remove what is set up as well</h4>
            <p class="hint" style="margin:0 0 10px">
              <b>Its settings, keys and passwords are gone after that</b>, and its devices and
              entities disappear.
              ${s.cleans_up?"It has a clean-up of its own, which runs then. What that deletes besides cannot be told from here.":"It has no clean-up of its own, so files that it has written stay."}
              What Home Assistant has recorded of them stays for as long as it keeps history, and
              their names and areas for 30 days, in case it is set up again.
            </p>
            <button class="danger" ?disabled=${n} @click=${()=>this.leaveNow(e,t,!0)}>
              Remove everything
            </button>
          </div>
        </div>
        <div class="actions">
          <button ?disabled=${n} @click=${()=>this.leaving=void 0}>Cancel</button>
        </div>
      </div>
    `}patch(e,t){this.act(e.id,()=>u.repos.patch(e.id,t),"Saved")}pinCommit(e,t){e.preventDefault();const s=e.target,n=String(new FormData(s).get("sha")??"").trim();n&&this.act(t.id,async()=>{const i=await u.repos.patch(t.id,{pinned_ref:n});return s.reset(),i},i=>`Pinned ${t.slug} to ${i.pinned_label??i.pinned_ref}`)}addException(e,t){e.preventDefault();const s=e.target,n=new FormData(s),i=String(n.get("sha")??"").trim(),a=String(n.get("note")??"").trim();i&&this.act(t.id,async()=>{await u.repos.addException(t.id,i,a),s.reset(),this.exceptionDraft=""},`Exception added: ${i.slice(0,12)} can be installed now`)}removeException(e,t){this.act(e.id,()=>u.repos.removeException(e.id,t),`Exception for ${t.slice(0,12)} removed`)}};ue([v({attribute:!1})],ne.prototype,"repo",2);ue([v({attribute:!1})],ne.prototype,"credentials",2);ue([h()],ne.prototype,"refs",2);ue([h()],ne.prototype,"exceptionDraft",2);ue([h()],ne.prototype,"leaving",2);ne=ue([k("psm-source-view")],ne);var Rs=Object.defineProperty,Is=Object.getOwnPropertyDescriptor,y=(e,t,s,n)=>{for(var i=n>1?void 0:n?Is(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Rs(t,s,i),i};const Hs={asking:0,allowed:1,denied:2,never:3};let $=class extends J{constructor(){super(...arguments),this.rid="",this.ai=[],this.tab="permissions",this.said="",this.credentials=[],this.processes={},this.machines=[],this.events=[]}async load(){const e=await u.repos.list();if(this.repo=e.find(t=>t.id===this.rid),!this.repo)return this.go({page:"list"});this.options??=await u.access(),this.repo.installed&&([this.one,this.helper]=await Promise.all([u.repos.permissions(this.rid),u.helper.status()]),[this.processes,this.machines,this.events]=await Promise.all([u.repos.process(this.rid).catch(()=>({})),u.machines.list().then(t=>t.machines).catch(()=>[]),u.history().catch(()=>[])]))}connectedCallback(){super.connectedCallback(),this.notice=this.said,this.addEventListener("show-code",e=>{this.show(e.detail)}),this.addEventListener("ask-somebody",e=>{this.askSomebody(e.detail)}),this.addEventListener("changed",()=>{this.begin()})}show(e){return this.code.show(this.rid,e,this.repo?.installed_ref??void 0)}askSomebody(e){return this.code.ask(this.rid,this.repo?.installed_ref??void 0,e)}render(){const e=this.repo;if(!e||!this.options)return r`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;const t=[["permissions","Permissions"],["source","Source and versions"]];return r`
      <p style="margin:0 0 10px">
        <button class="link" @click=${()=>this.go({page:"list"})}>‹ All extensions</button>
      </p>
      ${this.renderSaid()} ${this.renderTop(e)}
      ${e.installed?r`<div class="row" role="tablist" style="margin:0 0 12px; border-bottom:1px solid var(--psm-line)">
            ${t.map(([s,n])=>r`<button
                role="tab"
                aria-selected=${this.tab===s?"true":"false"}
                style="border:0; border-radius:0; border-bottom:2px solid ${this.tab===s?"var(--psm-accent)":"transparent"}"
                @click=${()=>this.tab=s}
              >${n}</button>`)}
          </div>`:l}
      ${this.tab==="source"||!e.installed?r`<psm-source-view .repo=${e} .credentials=${this.credentials}></psm-source-view>`:this.renderPermissions(e)}
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `}renderTop(e){const t=this.one,s=this.busy!=="",n=t?.how==="enforced"?Object.values(this.processes).map(i=>{const a=i.memory?`, ${Math.round(i.memory/1048576)} MB`:"";return`${i.running?"running":"not running"} in its own process${i.machine?` on ${i.machine}`:""}${a}`}).join("; "):t?.how==="declared"?"add-on":e.category==="integration"?"inside Home Assistant":e.category;return r`
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>${t?.name??e.name}</h2>
            <p class="hint" style="margin:0">
              ${e.slug} · ${e.installed_version??"not installed"}${n?` · ${n}`:""}
            </p>
          </div>
          ${e.installed&&!e.update_available?l:r`<button
                class="primary"
                ?disabled=${s}
                @click=${()=>this.go({page:"review",id:e.id})}
              >
                ${e.installed?`Review update ${e.available_version}`:"Review and install"}
              </button>`}
        </div>
        ${t?r`<p style="margin:10px 0 0">${_t(t)}</p>`:l}
        ${e.held_back?r`<p class="hint" style="margin:8px 0 0">
              ${e.held_back.version} is held back by the minimum release age.
            </p>`:l}
        ${e.last_error?r`<div class="banner bad" style="margin:10px 0 0">${e.last_error}</div>`:l}
      </div>
    `}renderPermissions(e){const t=this.one;if(!t)return r`<div class="card"><div class="empty">Reading its code…</div></div>`;const s=t.permissions.filter(a=>a.state!=="never"||a.asking.length),n=t.permissions.filter(a=>!s.includes(a)),i=Ee(t);return r`
      ${t.how==="none"?this.renderInside(e,t):l}
      ${i?r`<div class="banner" style="background:color-mix(in srgb, var(--psm-accent) 12%, transparent)">
            ${i===1?"One permission is waiting for you to decide. Until then it does not have it.":`${i} permissions are waiting for you to decide. Until then it does not have them.`}
          </div>`:l}
      ${this.options.groups.map(({id:a,title:o})=>{const d=s.filter(c=>z(this.options.permissions,c.id).group===a).sort((c,p)=>ft(c)-ft(p));return d.length?r`<section class="card group">
          <header><h2>${o}</h2></header>
          ${d.map(c=>this.renderEntry(t,c))}
        </section>`:l})}
      ${t.flags.length?r`<section class="card group">
            <header>
              <h2 class="grow">What stands out</h2>
              <button class="small" @click=${()=>this.askSomebody()}>Copy the whole report for an AI</button>
            </header>
            <p class="hint">
              This is about what no permission can hold: what it does with what it may have, over
              connections of its own, and in pages and cards. It is a guess, and code that wants to hide
              something can.
            </p>
            <psm-flags .flags=${t.flags}></psm-flags>
          </section>`:l}
      <psm-ai
        .rid=${this.rid}
        .ref=${e.installed_ref??""}
        @ai-said=${a=>this.ai=a.detail}
      ></psm-ai>
      ${this.renderBlocked(t)}
      ${t.how==="enforced"&&n.length?r`<details class="card">
            <summary>
              <b>Off, and never asked for: ${n.length===1?"1 permission":`${n.length} permissions`}</b>
            </summary>
            ${n.map(a=>this.renderEntry(t,a))}
          </details>`:l}
      ${e.category==="integration"?this.renderProcess(e):l} ${this.renderHistory(t)}
      <div class="card">
        <div class="row">
          <b class="grow">What the marks mean</b>
          ${t.flags.length?l:r`<button class="small" @click=${()=>this.askSomebody()}>Copy a report for an AI</button>`}
        </div>
        <dl style="margin-top:8px">
          ${["enforced","tried","guessed","declared","none"].map(a=>r`<dt>${ce(a)}</dt><dd>${je[a][1]}</dd>`)}
        </dl>
      </div>
    `}renderInside(e,t){if(e.category==="plugin")return r`<div class="danger-box">
        <h3>Nothing limits this card</h3>
        <p>
          It runs in the browser of whoever looks at it, and can do everything that they can: see and
          control all entities, change settings, and change the permissions here. What you see below is
          only what stands out in its code.
        </p>
      </div>`;if(e.category!=="integration"&&e.category!=="python_script"&&e.category!=="appdaemon")return l;const s=t.inside.length||t.note;return r`<div class="danger-box">
      <h3>Nothing limits this extension</h3>
      <p>
        It runs inside Home Assistant. It can read every password, control everything and run commands,
        whatever is set here.
        ${t.note?r`It does because ${t.note}. `:l}
        ${t.inside.length?r`It is made for that: ${t.inside.join(", ")}. `:l}
        What you see below is only what was read from its code.
      </p>
      ${e.category==="integration"&&this.helper?.isolates?r`<div class="actions">
            <button ?disabled=${this.busy!==""} @click=${()=>this.isolate(e,!0)}>
              ${s?"Try it in a process of its own…":"Move it to a process of its own…"}
            </button>
          </div>`:l}
    </div>`}renderEntry(e,t){const s=z(this.options.permissions,t.id),n=e.how==="enforced",i=this.busy!=="";return r`<div class="perm">
      <div>
        <h3>${s.name}</h3>
        <p class="hint">${s.what}</p>
        ${s.warns&&(t.state==="allowed"||t.asking.length)&&e.category!=="plugin"?r`<div class="note">${s.warns}</div>`:l}
        ${e.how==="declared"&&t.items.length?r`<p class="hint">${t.items.map(a=>a.text).join("; ")}</p>`:l}
        ${n&&t.state==="allowed"?r`<p class="hint">
              ${["see","control","scripts","mqtt","notify","assistant"].includes(t.id)?`Last used ${ot(t.used)}`:l}
              ${t.items.some(a=>a.orders)?"It may change a file that Home Assistant takes orders from, and with that do anything that Home Assistant can.":l}
            </p>`:l}
        ${t.asking.length?this.renderAsking(e,t):l}
        ${Ct(this.ai,t.id,t.asking.flatMap(a=>a.places??[]),a=>{this.show(a)})}
      </div>
      <div class="act">
        ${ce(t.how)} ${kt(t)}
        ${e.how==="none"?e.category==="plugin"?r`<span class="pill bad">Cannot be denied</span>`:r`<span class="pill bad">Cannot be denied</span>`:t.asking.length&&t.state!=="allowed"?r`<span class="pill ask">Asking</span>`:xt(t)}
        ${n?r`<button class="small" ?disabled=${i} @click=${()=>this.edit(t)}>
              ${t.state==="allowed"?"Change…":"Allow…"}
            </button>`:l}
      </div>
    </div>`}renderAsking(e,t){const s=this.busy!=="",n=t.asking.filter(o=>o.how==="tried"),i=t.asking.filter(o=>o.how==="guessed"),a=(o,d)=>{if(!o.length)return l;const c=o.slice(0,8);return r`<div class="want">
        ${ce(d)}
        ${c.map(p=>r`<div style="margin-top:4px">
            ${Ue(p)}
            ${this.renderWanted(p)}
            ${Ye(p.places,g=>{this.show(g)})}
          </div>`)}
        ${o.length>c.length?r`<div class="hint">and ${o.length-c.length} more</div>`:l}
        ${e.how==="enforced"?r`<div class="row">
              ${this.canAllow(o)?r`<button class="small primary" ?disabled=${s} @click=${()=>this.allow(t,o)}>
                    ${o.length===1?"Allow this":`Allow these ${o.length}`}
                  </button>`:l}
              <button class="small" ?disabled=${s} @click=${()=>this.edit(t)}>Choose…</button>
              <button class="small" ?disabled=${s} @click=${()=>this.refuse(o)}>Keep denied</button>
              ${d==="guessed"?r`<button class="small" @click=${()=>this.askSomebody(`want:${o[0].name}`)}>
                    Copy for an AI
                  </button>`:l}
            </div>`:l}
      </div>`};return r`${a(n,"tried")}${a(i,"guessed")}`}renderWanted(e){const t=(e.opens??"").toLowerCase(),s=(e.wanted??[]).filter(n=>!t.includes(n.toLowerCase()));return s.length?r`<div class="hint mono">${s.slice(0,4).join(", ")}</div>`:l}canAllow(e){return e.every(t=>t.allowed_by.secret!=="*")}renderBlocked(e){return e.blocked.length?r`<details class="card">
      <summary><b>Refused, and nothing allows it: ${e.blocked.length}</b></summary>
      <p class="hint" style="margin:8px 0">
        It reached for parts of Home Assistant that are no extension's business. If something of it does
        not work, this may be why, and it is something for whoever wrote it.
      </p>
      ${e.blocked.map(t=>r`<div class="mono hint">${t.wanted.join(", ")}</div>`)}
    </details>`:l}renderProcess(e){const t=this.busy!=="";return r`<section class="card group">
      <header><h2>Where it runs</h2></header>
      <label class="inline" style="margin:6px 0 0">
        <input
          type="checkbox"
          ?disabled=${t}
          .checked=${te(e.isolated)}
          @change=${s=>this.isolate(e,s.target.checked)}
        />
        In a process of its own, which can neither hold up nor bring down Home Assistant
      </label>
      ${Object.values(this.processes).map(s=>r`
          ${s.ended?r`<p class="hint">Last ended ${ot(s.ended.at)}: ${s.ended.why}</p>`:l}
          ${s.not_confined.length?r`<div class="banner warn" style="margin:8px 0 0">
                Not everything holds it here: ${s.not_confined.join("; ")}
              </div>`:l}
        `)}
      ${e.isolation_active&&this.machines.length?r`<label style="margin:12px 0 0">
            <span>On this machine</span>
            <select
              ?disabled=${t}
              @change=${s=>this.move(e,s.target.value||null)}
            >
              <option value="" ?selected=${!e.machine}>the one that Home Assistant is on</option>
              ${this.machines.map(s=>r`<option value=${s.name} ?selected=${s.name===e.machine}>
                  ${s.name}${s.problem?" (does not answer)":""}
                </option>`)}
            </select>
          </label>`:l}
    </section>`}renderHistory(e){const t=this.events.filter(s=>e.domains.includes(s.domain)).reverse();return t.length?r`<details class="card">
      <summary><b>History of its permissions: ${t.length}</b></summary>
      ${t.map(s=>r`<div class="part">
          <span class="hint">
            ${new Date(s.at*1e3).toLocaleString()}${s.by?` by ${s.by}`:""}${s.new?", new":""}
          </span>
          ${s.removed?r`<div>Removed</div>`:l}
          ${s.gained?.map(n=>r`<div>+ ${n}</div>`)}
          ${s.lost?.map(n=>r`<div class="hint">− ${n}</div>`)}
        </div>`)}
    </details>`:l}async edit(e,t=[]){const s=z(this.options.permissions,e.id),n=["entities","names"].includes(s.kind)?await u.choices().catch(()=>{}):void 0,i=await this.editor.open({info:s,who:this.one.name,own:this.one.domains,access:t.length?Le(M(this.repo.access),t):this.repo.access,options:this.options,choices:n});i&&await this.act(this.rid,async()=>{const{note:a}=await u.repos.setAccess(this.rid,i);return e.asking.length&&await u.repos.refuse(this.rid,e.asking.map(o=>o.name)),a},a=>a?`Saved, but ${a}`:"Saved, and it has started again with that")}allow(e,t){const s=z(this.options.permissions,e.id),n=t.some(i=>i.allowed_by.write&&i.opens?.includes("anything"));if(s.group==="all"||n||t.some(i=>Object.values(i.allowed_by).includes("*")))return void this.edit(e,t);this.act(this.rid,()=>u.repos.allow(this.rid,t.map(i=>i.allowed_by)),({note:i})=>i?`Saved, but ${i}`:"Allowed, and it has started again with that")}refuse(e){this.act(this.rid,()=>u.repos.refuse(this.rid,e.map(t=>t.name)),"It stays denied, and you are not asked again")}async isolate(e,t){if(t&&!e.access)return await this.act(e.id,()=>u.repos.patch(e.id,{isolated:t}),""),this.go({page:"review",id:e.id,ref:e.installed_ref??void 0});if(!t)return this.go({page:"review",id:e.id,ref:e.installed_ref??void 0,inside:!0});await this.act(e.id,async()=>(await u.repos.patch(e.id,{isolated:t}),await u.repos.install(e.id,e.installed_ref??void 0)),s=>St(e,s))}move(e,t){this.act(e.id,()=>u.repos.setMachine(e.id,t),({note:s})=>s?`Saved, but ${s}`:`It runs on ${t??"this machine"} now`)}};y([v()],$.prototype,"rid",2);y([h()],$.prototype,"ai",2);y([v()],$.prototype,"tab",2);y([v()],$.prototype,"said",2);y([v({attribute:!1})],$.prototype,"credentials",2);y([h()],$.prototype,"repo",2);y([h()],$.prototype,"one",2);y([h()],$.prototype,"options",2);y([h()],$.prototype,"processes",2);y([h()],$.prototype,"machines",2);y([h()],$.prototype,"helper",2);y([h()],$.prototype,"events",2);y([ae("psm-access-dialog")],$.prototype,"editor",2);y([ae("psm-code")],$.prototype,"code",2);$=y([k("psm-extension-view")],$);const ft=e=>e.asking.length?0:Hs[e.state];var Ds=Object.defineProperty,Ns=Object.getOwnPropertyDescriptor,U=(e,t,s,n)=>{for(var i=n>1?void 0:n?Ns(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Ds(t,s,i),i};let P=class extends J{constructor(){super(...arguments),this.permission="see",this.all=[],this.repos=[],this.events=[],this.search="",this.wanted="any",this.wide="any"}async load(){[this.options,this.all,this.repos,this.events]=await Promise.all([this.options??u.access(),u.permissions(),u.repos.list(),u.history().catch(()=>[])])}rows(e){return this.all.filter(t=>t.category!=="theme").map(t=>({one:t,entry:t.permissions.find(s=>s.id===e)}))}free(e){return e.how==="none"}render(){if(!this.options)return r`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;const e=z(this.options.permissions,this.permission);return r`
      ${this.renderSaid()}
      <select
        class="narrow"
        aria-label="Permission"
        @change=${t=>this.permission=t.target.value}
      >
        ${this.options.permissions.map(t=>r`<option value=${t.id} ?selected=${t.id===this.permission}>${t.name}</option>`)}
      </select>
      <div class="split">
        <aside class="card side">
          ${this.options.groups.map(t=>r`<h3>${t.title}</h3>
              ${this.options.permissions.filter(s=>s.group===t.id).map(s=>this.renderChoice(s.id,s.name))}`)}
        </aside>
        <div>
          <div class="card">
            <h2>${e.name}</h2>
            <p class="hint" style="margin:0">${e.what}</p>
            ${e.warns?r`<div class="note">${e.warns}</div>`:l}
            ${this.renderFilters()}
          </div>
          ${this.renderRows(e.id)}
        </div>
      </div>
      ${this.renderHistory()} <psm-access-dialog></psm-access-dialog>
    `}renderChoice(e,t){const s=this.rows(e),n=s.filter(a=>a.one.how==="enforced"&&a.entry.asking.length).length,i=s.filter(a=>this.free(a.one)||a.entry.state==="allowed").length;return r`<button
      aria-current=${e===this.permission?"true":"false"}
      @click=${()=>this.permission=e}
    >
      <span>${t}</span>
      <span class="row" style="gap:4px; flex-wrap:nowrap">
        ${n?r`<span class="pill ask" title="${n} asking">${n}</span>`:l}
        <span class="pill plain" title="${i} have it">${i}</span>
      </span>
    </button>`}renderFilters(){const e=(t,s,n)=>r`<option value=${s} ?selected=${t===s}>${n}</option>`;return r`<div class="row" style="margin-top:12px">
      <input
        class="grow"
        type="search"
        placeholder="Search extensions, addresses, entities"
        aria-label="Search"
        .value=${this.search}
        @input=${t=>this.search=t.target.value}
      />
      <select style="width:auto" aria-label="State" @change=${t=>this.wanted=t.target.value}>
        ${e(this.wanted,"any","Any state")} ${e(this.wanted,"allowed","Allowed")}
        ${e(this.wanted,"asking","Asking")} ${e(this.wanted,"denied","Denied")}
        ${e(this.wanted,"never","Never asked")}
      </select>
      <select style="width:auto" aria-label="How much" @change=${t=>this.wide=t.target.value}>
        ${e(this.wide,"any","Everything or a list")} ${e(this.wide,"wide","Everything")}
        ${e(this.wide,"list","A list")}
      </select>
    </div>`}fits({one:e,entry:t}){const s=[e.name,e.slug,...t.items.map(a=>a.text),...t.asking.map(Ue)];if(this.search&&!s.join(" ").toLowerCase().includes(this.search.toLowerCase()))return!1;const n=this.free(e),i=n||t.wide;return this.wide==="wide"&&!i||this.wide==="list"&&(i||!t.items.length)?!1:this.wanted==="any"?!0:this.wanted==="asking"?e.how==="enforced"&&t.asking.length>0:this.wanted===(n?"allowed":t.state)}renderRows(e){const t=this.rows(e).filter(a=>this.fits(a)),s=a=>this.free(a.one),n=a=>!s(a)&&a.one.how==="enforced"&&a.entry.asking.length>0,i=[["No limits",s],["Asking",n],["Allowed",a=>!s(a)&&!n(a)&&a.entry.state==="allowed"],["Denied",a=>!s(a)&&!n(a)&&a.entry.state==="denied"],["Never asked",a=>!s(a)&&!n(a)&&a.entry.state==="never"]];return t.length?i.map(([a,o])=>{const d=t.filter(o);return d.length?r`<section class="card group">
        <header><h2 class="grow">${a}</h2><span class="hint">${d.length}</span></header>
        ${d.map(c=>this.renderRow(c,e))}
      </section>`:l}):r`<div class="card"><div class="empty">Nothing fits this search.</div></div>`}renderRow({one:e,entry:t},s){const n=this.free(e),i=t.asking.slice(0,4).map(Ue).join("; ");return r`<div class="perm">
      <div>
        <button class="link" @click=${()=>this.go({page:"extension",id:e.id})}><b>${e.name}</b></button>
        <p class="hint" style="overflow-wrap:anywhere">
          ${n?e.category==="plugin"?"A card, so it can do what whoever looks at it can":"Runs inside Home Assistant, so it can do this without being asked":t.asking.length&&e.how==="enforced"?`Wants: ${i}`:t.items.length?t.items.map(Ve).join(", "):e.slug}
        </p>
      </div>
      <div class="act">
        ${ce(n?"none":t.how)} ${n?r`<span class="pill wild">Everything</span>`:kt(t)}
        ${n?r`<span class="pill bad">Cannot be denied</span>`:t.asking.length&&e.how==="enforced"&&t.state!=="allowed"?r`<span class="pill ask">Asking</span>`:xt(t)}
        ${e.how==="enforced"?r`<button class="small" ?disabled=${this.busy!==""} @click=${()=>this.edit(e,s)}>
              ${t.state==="allowed"?"Change…":"Allow…"}
            </button>`:l}
      </div>
    </div>`}renderHistory(){const e=this.events.filter(t=>t.gained?.length).slice(-30).reverse();return e.length?r`<details class="card">
      <summary><b>When extensions were allowed more</b></summary>
      ${e.map(t=>r`<div class="part">
          <b>${t.name??t.domain}</b>
          <span class="hint">
            ${new Date(t.at*1e3).toLocaleString()}${t.by?` by ${t.by}`:""}${t.new?", new":""}
          </span>
          ${t.gained.map(s=>r`<div>+ ${s}</div>`)}
        </div>`)}
    </details>`:l}async edit(e,t){const s=z(this.options.permissions,t),n=["entities","names"].includes(s.kind)?await u.choices().catch(()=>{}):void 0,i=await this.editor.open({info:s,who:e.name,own:e.domains,access:this.repos.find(o=>o.id===e.id)?.access??null,options:this.options,choices:n});if(!i)return;const a=e.permissions.find(o=>o.id===t).asking.map(o=>o.name);await this.act(e.id,async()=>{const{note:o}=await u.repos.setAccess(e.id,i);return a.length&&await u.repos.refuse(e.id,a),o},o=>o?`Saved, but ${o}`:`Saved, and ${e.name} has started again with that`)}};P.styles=[O,T,re,W`
      .split {
        display: grid;
        grid-template-columns: 270px minmax(0, 1fr);
        gap: 12px;
        align-items: start;
      }
      .side {
        padding: 8px;
        position: sticky;
        top: 8px;
        max-height: calc(100vh - 16px);
        overflow: auto;
      }
      .side h3 {
        padding: 10px 8px 4px;
        font-size: 12px;
        color: var(--psm-muted);
      }
      .side button {
        display: flex;
        width: 100%;
        gap: 6px;
        align-items: center;
        justify-content: space-between;
        padding: 6px 8px;
        border: 0;
        text-align: left;
      }
      .side button[aria-current="true"] {
        background: color-mix(in srgb, var(--psm-accent) 16%, transparent);
        font-weight: 600;
      }
      select.narrow {
        display: none;
      }
      @media (max-width: 720px) {
        .split {
          grid-template-columns: 1fr;
        }
        .side {
          display: none;
        }
        select.narrow {
          display: block;
          margin-bottom: 10px;
        }
      }
    `];U([v()],P.prototype,"permission",2);U([h()],P.prototype,"all",2);U([h()],P.prototype,"repos",2);U([h()],P.prototype,"options",2);U([h()],P.prototype,"events",2);U([h()],P.prototype,"search",2);U([h()],P.prototype,"wanted",2);U([h()],P.prototype,"wide",2);U([ae("psm-access-dialog")],P.prototype,"editor",2);P=U([k("psm-permissions-view")],P);var js=Object.defineProperty,Us=Object.getOwnPropertyDescriptor,Z=(e,t,s,n)=>{for(var i=n>1?void 0:n?Us(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&js(t,s,i),i};const Ls=[["","detect automatically"],["integration","integration"],["plugin","Lovelace card"],["theme","theme"],["python_script","python script"],["appdaemon","AppDaemon app"],["addon","Home Assistant add-on"]];let N=class extends J{constructor(){super(...arguments),this.credentials=[],this.items=[],this.all=[],this.adding=!1,this.hacs=[],this.loaded=!1}async load(){this.items=await u.repos.list(),this.loaded=!0,this.helper=await u.helper.status(),this.all=await u.permissions(),this.hacs=(await u.hacs.list()).repositories.filter(e=>e.supported&&!e.ours)}render(){const e=this.items.filter(i=>i.update_available).length,t=this.all.filter(Ee).length,s=this.all.filter(i=>this.isFree(i)).length,n=[`${this.items.length} here`,e?`${e} with an update`:"",t?`${t} asking for something`:"",s?`${s} without limits`:""];return r`
      ${this.renderSaid()} ${this.renderUntried()}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Extensions</h2>
            <p class="hint" style="margin:0">${n.filter(Boolean).join(", ")}</p>
          </div>
          <button ?disabled=${this.busy!==""} @click=${this.checkAll}>Check for updates</button>
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add extension"}
          </button>
        </div>
      </div>

      ${this.adding?this.renderAdd():l}
      ${this.items.length===0&&!this.adding&&this.loaded?r`<div class="card"><div class="empty">Nothing here yet.</div></div>`:[...this.items].sort((i,a)=>this.weight(a)-this.weight(i)).map(i=>this.renderRow(i))}
      ${this.hacs.length?this.renderHacs():l}
    `}isFree(e){return e?.how==="none"&&["integration","plugin","python_script","appdaemon"].includes(e.category)}weight(e){const t=this.all.find(s=>s.id===e.id);return(t?Ee(t)*10:0)+(e.update_available?5:0)+(this.isFree(t)?1:0)}renderRow(e){const t=this.all.find(i=>i.id===e.id),s=t?Ee(t):0,n=t?.flags.some(i=>["sign-in","psm","obfuscated"].includes(i.name));return r`<button class="ext" @click=${()=>this.go({page:"extension",id:e.id})}>
      <span class="grow" style="flex-basis:320px">
        <b>${t?.name??e.name}</b> <span class="hint">${e.installed_version??""}</span><br />
        <span class="hint">${t?_t(t):e.installed?e.slug:`${e.slug}, not installed`}</span>
        ${e.last_error?r`<br /><span style="color:var(--psm-bad); font-size:13px">${e.last_error}</span>`:l}
      </span>
      ${this.isFree(t)?r`<span class="pill bad">
            ${t.category==="plugin"?"No limits: a card":"No limits: runs inside Home Assistant"}
          </span>`:l}
      ${n?r`<span class="pill warn">Suspicious code</span>`:l}
      ${s?r`<span class="pill ask">${s} to decide</span>`:l}
      ${e.update_available?r`<span class="pill ok">${e.pinned?"Pinned, ":""}Update ${e.available_version}</span>`:l}
      ${e.held_back?r`<span class="pill plain">${e.held_back.version} held back</span>`:l}
      ${e.category==="addon"?r`<span class="pill plain">Add-on</span>`:l}
      ${e.installed?l:r`<span class="pill plain">Not installed</span>`}
    </button>`}renderUntried(){const e=this.helper?.untried,t=this.items.filter(s=>s.isolation_active).length;return!e||!t?l:r`<div class="banner warn">
      Home Assistant ${e} is on offer, and this version of the Private Source Manager was not
      made for it yet.
      ${t===1?"One integration here runs in a process of its own":`${t} integrations here run in processes of their own`},
      and may be refused something that is new in it. If you can wait, look for an update of this
      add-on first.
    </div>`}renderAdd(){return r`
      <div class="card">
        <h3>Add an extension</h3>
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
                ${this.credentials.map(e=>r`<option value=${e.id}>${e.label} (${e.kind}, ${e.tier})</option>`)}
              </select>
            </label>
            <label>
              <span>Category</span>
              <select name="category">
                ${Ls.map(([e,t])=>r`<option value=${e}>${t}</option>`)}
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
            ${this.hacs.map(e=>r`<tr>
                <td>${e.full_name} <span class="hint">${e.category}</span></td>
                <td>${e.version??""}</td>
                <td style="text-align:right">
                  <button class="small" ?disabled=${this.busy!==""} @click=${()=>this.takeOver([e])}>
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
    `}onAdd(e){e.preventDefault();const t=new FormData(e.target),s={url:String(t.get("url")??"").trim(),credential_id:String(t.get("credential_id")??"")||null,category:String(t.get("category")??"")||null,ref_kind:String(t.get("ref_kind")??"tag"),pinned_ref:String(t.get("pinned_ref")??"").trim()||null,auto_update:t.get("auto_update")==="on"};this.act("add",async()=>{const{id:n}=await u.repos.add(s);this.adding=!1,this.go({page:"review",id:n})},"Added")}takeOver(e){this.act("hacs",async()=>{const t=[];for(const s of e)try{const{modified:n,note:i}=await u.hacs.takeOver(s.id);n.length&&t.push(`${s.full_name} has files that were changed by hand, and the next update replaces them: ${n.join(", ")}`),i&&t.push(i)}catch(n){t.push(`${s.full_name}: ${xe(n)}`)}return t},t=>t.join(". ")||`Took over ${e.map(s=>s.full_name).join(", ")}`)}checkAll(){this.act("all",()=>u.updates.check(),e=>{const t=e.held_back?.length??0;return`Checked ${e.checked}, ${e.updates.length} with updates${t?`, ${t} held back by minimum age`:""}${e.reading?.length?`, ${e.reading.length} being read by an AI before they are installed`:""}${Object.keys(e.asking??{}).length?`, ${Object.keys(e.asking??{}).length} asking for more`:""}${e.skipped_locked?`, ${e.skipped_locked} skipped while locked`:""}`})}};N.styles=[O,T,re,W`
      button.ext {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 14px;
        align-items: center;
        width: 100%;
        margin-bottom: 8px;
        padding: 13px 18px;
        border-radius: var(--psm-radius);
        background: var(--psm-card);
        text-align: left;
        font-size: 14px;
      }
    `];Z([v({attribute:!1})],N.prototype,"credentials",2);Z([h()],N.prototype,"items",2);Z([h()],N.prototype,"all",2);Z([h()],N.prototype,"adding",2);Z([h()],N.prototype,"hacs",2);Z([h()],N.prototype,"helper",2);Z([h()],N.prototype,"loaded",2);N=Z([k("psm-repos-view")],N);var Ms=Object.defineProperty,zs=Object.getOwnPropertyDescriptor,A=(e,t,s,n)=>{for(var i=n>1?void 0:n?zs(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Ms(t,s,i),i};let b=class extends J{constructor(){super(...arguments),this.rid="",this.ai=[],this.inside=!1,this.choice={},this.draft=M(null),this.sure=!1}async load(){if(this.repo=(await u.repos.list()).find(e=>e.id===this.rid),!this.repo)return this.go({page:"list"});this.options??=await u.access(),this.helper=await u.helper.status(),!this.review&&(this.review=await u.repos.review(this.rid,this.ref),this.draft=M(this.repo.access))}connectedCallback(){super.connectedCallback(),this.addEventListener("show-code",e=>{this.show(e.detail)}),this.addEventListener("ask-somebody",e=>{this.askSomebody(e.detail)})}show(e){return this.code.show(this.rid,e,this.review?.sha)}askSomebody(e){return this.code.ask(this.rid,this.review?.sha,e)}get held(){return this.repo?.category==="integration"&&!!this.helper?.isolates&&this.repo.isolated&&!this.inside}groups(){const e=[];for(const t of this.review?.decisions??[]){const s=e.find(n=>n.id===t.id);s?s.asks.push(t):e.push({id:t.id,asks:[t]})}return e}render(){const{repo:e,review:t,options:s}=this,n=r`<p style="margin:0 0 10px">
      <button class="link" @click=${()=>this.leave()}>‹ Back</button>
    </p>`;if(!e||!t||!s)return r`${n}${this.renderSaid()}
        ${this.error?l:r`<div class="card"><div class="empty">Reading its code, without running any of it…</div></div>`}`;const i=this.held?this.groups():[],a=i.filter(p=>!this.choice[p.id]).length,o=i.filter(p=>this.choice[p.id]==="deny").length,d=e.installed_ref===t.sha,c=d?this.inside?"Run it inside":"Move it":e.installed?"Update":"Install";return r`
      ${n} ${this.renderSaid()}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>
              ${d?this.inside?"Run inside Home Assistant:":"A process of its own:":c} ${e.name}
            </h2>
            <p class="hint" style="margin:0">
              ${e.slug} · ${t.installed?`${t.installed} → `:""}${t.version}
            </p>
          </div>
          <button @click=${()=>this.askSomebody()}>Copy the whole report for an AI</button>
        </div>
        ${this.held?r`<p style="margin:10px 0 0">
              ${i.length?e.access?`${i.length===1?"One thing is new and needs":`${i.length} things are new and need`} a decision. The rest stays as you have it.`:"It gets a process of its own. It always has its own entities, and has nothing else until you allow it.":e.access?"It wants nothing that you have not decided on already.":"Nothing in its code points to anything that would have to be allowed."}
            </p>`:l}
      </div>
      ${this.held?l:this.renderNoLimits(e,t)}
      ${this.held&&t.changes.length?this.renderChanges(t):l}
      ${this.held&&t.inside.length?r`<div class="banner warn">
            It uses something that only works inside Home Assistant (${t.inside.map(p=>p.name).join(", ")}).
            In a process of its own some of it will not work.
          </div>`:l}
      ${i.length?r`<section class="card group">
            <header><h2>To decide</h2></header>
            ${i.map(p=>this.renderGroup(p))}
          </section>`:l}
      ${this.renderFlags(t)}
      ${this.needsTrust(e)?r`<psm-ai
            .rid=${this.rid}
            .ref=${this.ref}
            @ai-said=${p=>this.ai=p.detail}
          ></psm-ai>`:l}
      ${this.renderWhatElse(t)} ${this.renderRights(t)}
      <div class="card">
        <div class="row">
          <p class="grow hint" style="margin:0">
            ${a?`${a} still to decide.`:o?`${o} denied. Some of it may not work, and you can change that at any time.`:i.length?"All decided.":l}
          </p>
          <button ?disabled=${this.busy!==""} @click=${()=>this.leave()}>Not now</button>
          <button
            class="primary"
            ?disabled=${this.busy!==""||a>0||!this.held&&this.needsTrust(e)&&!this.sure}
            @click=${()=>this.install(e)}
          >
            ${this.busy?"Working…":c}
          </button>
        </div>
      </div>
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `}leave(){this.go(this.repo?.installed?{page:"extension",id:this.rid}:{page:"list"})}needsTrust(e){return["integration","plugin","python_script","appdaemon"].includes(e.category)}renderNoLimits(e,t){if(!this.needsTrust(e))return l;const s=e.category==="plugin",n=e.category==="integration"&&!this.helper?.isolates;return r`<div class="danger-box">
      <h3>Nothing will limit ${s?"this card":"this extension"}</h3>
      <p>
        ${s?"It runs in the browser of whoever looks at it, and can do everything that they can: see and control all entities, change settings, and change the permissions here.":"It will run inside Home Assistant. It can read every password, control everything and run commands."}
        ${n?r`<br />To run it in a process of its own takes the current helper. Install or update that on the
              Settings tab first.`:l}
        ${t.flags.length?"Look at what stands out in its code below.":"What was read from its code is below."}
      </p>
      <label class="inline" style="margin:12px 0 0">
        <input type="checkbox" @change=${i=>this.sure=i.target.checked} />
        I trust it as much as Home Assistant itself
      </label>
    </div>`}renderChanges(e){return r`<div class="banner warn">
      It changes ${e.changes.map(t=>t.name).join(", ")} while it runs, which Home Assistant may use as
      well. In a process of its own it changes only its own copy. If it is there to guard or to alter Home
      Assistant, <b>it does nothing there</b>, even if it says that it is running.
      <div class="actions">
        <button @click=${()=>this.inside=!0}>Run it inside Home Assistant, without any limits…</button>
      </div>
    </div>`}renderGroup(e){const t=z(this.options.permissions,e.id),s=this.choice[e.id],n=t.kind==="entities",i=e.asks.some(o=>"network"in o.allowed_by||"permission"in o.allowed_by)&&!!t.kind,a=this.chosenText(e.id);return r`<div class="perm">
      <div>
        <h3>${t.name}</h3>
        <p class="hint">${t.what}</p>
        ${e.asks.map(o=>r`<div style="margin-top:4px">
            ${o.opens}${o.what&&o.what!==o.opens?r` <span class="hint">${o.what}</span>`:l}
            ${Ye(o.places,d=>{this.show(d)})}
          </div>`)}
        ${t.warns?r`<div class="note">${t.warns}</div>`:l}
        ${Ct(this.ai,e.id,e.asks.flatMap(o=>o.places??[]),o=>{this.show(o)})}
        ${s==="chosen"||s==="allow"?r`<p style="margin-top:6px"><span class="pill ${i&&s==="allow"?"wild":"list"}">${a}</span></p>`:l}
      </div>
      <div class="act">
        ${ce("guessed")}
        <button class="small" @click=${()=>this.askSomebody(`want:${e.asks[0].name}`)}>Copy for an AI</button>
        <span class="seg" role="group" aria-label=${t.name}>
          <button aria-pressed=${s==="deny"?"true":"false"} @click=${()=>this.deny(e)}>Deny</button>
          ${n||e.asks.some(o=>o.allowed_by.secret==="*")?l:r`<button
                aria-pressed=${s==="allow"?"true":"false"}
                @click=${()=>this.allow(e)}
              >
                ${i?"Allow all":e.asks.length===1?"Allow":"Allow these"}
              </button>`}
          ${t.kind?r`<button aria-pressed=${s==="chosen"?"true":"false"} @click=${()=>this.choose(e)}>
                Choose…
              </button>`:l}
        </span>
      </div>
    </div>`}chosenText(e){const t=this.draft;if(e==="see"||e==="control"){const n=t[e],i=[n.ha==="all"?"all of Home Assistant's":"",n.ext==="all"?"all of other extensions'":""],a=n.rules.map(([o,d,c])=>Ve({text:c,by:d,never:o==="deny"}));return[...i,...a].filter(Boolean).join(", ")||"only its own"}return e==="internet"||e==="lan"?t.network[e]==="all"?"Everything":t.network.hosts.join(", ")||"nothing":t.permissions.includes(e)?"Allowed":{scripts:t.shares.starts,mqtt:t.shares.topics,secrets:[...t.shares.secrets,...t.shares.storage],others:t.shares.integrations,unreviewed:[...t.shares.actions,...t.shares.calls],files:t.shares.files.map(n=>`${n.path} (${n.write?"change":"read"})`),devices:t.devices.map(n=>this.options.devices[n]??n)}[e]?.join(", ")||"nothing"}set(e,t){this.choice={...this.choice,[e]:t}}deny(e){this.draft=Fs(this.draft,M(this.repo.access),e),this.set(e.id,"deny")}async allow(e){const t=z(this.options.permissions,e.id);if(t.group==="all"&&!t.kind)return this.choose(e);this.draft=Le(this.draft,e.asks),this.set(e.id,"allow")}async choose(e){const t=z(this.options.permissions,e.id),s=["entities","names"].includes(t.kind)?await u.choices().catch(()=>{}):void 0,n=Le(this.draft,e.asks.filter(a=>!Object.values(a.allowed_by).includes("*"))),i=await this.editor.open({info:t,who:this.repo.name,own:[],access:this.choice[e.id]==="chosen"?this.draft:n,options:this.options,choices:s});i&&(this.draft=M(i),this.set(e.id,this.chosenText(e.id)==="nothing"||this.chosenText(e.id)==="only its own"?"deny":"chosen"))}renderFlags(e){const t=e.changed?.flags??[],s=e.changed?t:e.flags,n=e.changed?e.flags.length:0;return!s.length&&!n?l:r`<section class="card group">
      <header><h2>What stands out in its code</h2></header>
      <p class="hint" style="margin:0 0 6px">
        ${e.changed?s.length?"This is new in this version.":"Nothing new stands out in this version.":"This is about what no permission can hold. Most of it can be harmless."}
      </p>
      <psm-flags .flags=${s} .fresh=${!!e.changed}></psm-flags>
    </section>`}renderWhatElse(e){const t=e.changed,s=e.changed_files,n=e.packages,i=n.filter(o=>o.problem),a=t?[...t.packages.map(o=>o.from?o.to?`Python package ${o.name} ${o.from} is now ${o.to}`:`No longer needs ${o.name}`:`New Python package ${o.name} ${o.to??""}`),...t.gone.map(o=>`No longer: ${o}`)]:[];return r`
      ${a.length||s.length?r`<section class="card">
            <h2 style="font-size:16px">What else changed</h2>
            <ul style="margin:6px 0 0; padding-left:20px">${a.map(o=>r`<li>${o}</li>`)}</ul>
            ${s.length?r`<details style="margin-top:8px">
                  <summary>${s.length===1?"1 file":`${s.length} files`} changed</summary>
                  ${s.map(o=>r`<div class="mono hint">${o.how} ${o.path}</div>`)}
                </details>`:l}
          </section>`:l}
      ${!t&&n.length?r`<details class="card">
            <summary><b>Python packages that come along: ${n.length}</b></summary>
            ${n.map(o=>r`<div class="part">
                ${o.name} ${o.version??"(any version)"}
                <span class="hint">
                  ${o.by?.length?`for ${o.by.join(", ")};`:""} ${o.uploaded?`uploaded ${new Date(o.uploaded).toLocaleDateString()}`:""} ${o.problem??""}
                </span>
              </div>`)}
          </details>`:l}
      ${i.length?r`<div class="banner warn">
            ${i.map(o=>o.name).join(", ")} could not be read, so there may be more to it.
          </div>`:l}
      ${e.unclear.length||e.programs.length?r`<details class="card">
            <summary><b>Also worth knowing: ${e.unclear.length+e.programs.length}</b></summary>
            ${e.programs.map(o=>r`<div class="part">Starts the program <code>${o.name}</code>
              <div class="hint mono">${o.places.join(", ")}</div></div>`)}
            ${e.unclear.map(o=>r`<div class="part">It ${o.name}
              <div class="hint mono">${o.places.join(", ")}</div></div>`)}
          </details>`:l}
    `}renderRights(e){return e.rights.length?r`<section class="card group">
      <header><h2>What it declares</h2></header>
      ${e.rights.map(t=>r`<div class="perm"><div>${t.name}</div><div class="act">${ce("declared")}</div></div>`)}
    </section>`:l}async install(e){this.busy=e.id,this.error="";try{const t=this.held?this.draft:void 0;this.inside&&e.isolated&&await u.repos.patch(e.id,{isolated:!1});const s=await u.repos.install(e.id,this.ref,t);this.go({page:"extension",id:e.id,notice:St(e,s)})}catch(t){this.error=xe(t),t instanceof x&&t.code==="AsksForMore"&&(this.review=void 0,this.choice={},await this.begin())}finally{this.busy=""}}};A([v()],b.prototype,"rid",2);A([v()],b.prototype,"ref",2);A([h()],b.prototype,"ai",2);A([v({type:Boolean})],b.prototype,"inside",2);A([h()],b.prototype,"repo",2);A([h()],b.prototype,"review",2);A([h()],b.prototype,"options",2);A([h()],b.prototype,"helper",2);A([h()],b.prototype,"choice",2);A([h()],b.prototype,"draft",2);A([h()],b.prototype,"sure",2);A([ae("psm-access-dialog")],b.prototype,"editor",2);A([ae("psm-code")],b.prototype,"code",2);b=A([k("psm-review-view")],b);function Fs(e,t,s){const n=M(e),{id:i,asks:a}=s,o=(d,c,p)=>[...d.filter(g=>!p(g)),...c.filter(p)];if(n.permissions=o(n.permissions,t.permissions,d=>d===i),(i==="see"||i==="control")&&(n[i]=structuredClone(t[i])),i==="devices"&&(n.devices=[...t.devices]),i==="internet"||i==="lan"){const d=a.map(c=>c.allowed_by.host);n.network[i]=t.network[i],n.network.hosts=o(n.network.hosts,t.network.hosts,c=>d.includes(c))}i==="files"&&(n.shares.files=structuredClone(t.shares.files));for(const{allowed_by:d}of a)for(const[c,p]of Object.entries(At))d[c]&&(n.shares[p]=[...t.shares[p]]);return n}var Ws=Object.defineProperty,qs=Object.getOwnPropertyDescriptor,H=(e,t,s,n)=>{for(var i=n>1?void 0:n?qs(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Ws(t,s,i),i};let C=class extends w{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.scanned=[],this.scannedHost="",this.removing=""}connectedCallback(){super.connectedCallback(),this.loadHelper(),this.loadCertificates(),this.loadMachines()}async loadMachines(){try{this.machines=await u.machines.list()}catch{this.machines=void 0}}async loadCertificates(){try{this.certificates=await u.certificates.list()}catch{this.certificates=void 0}}async loadHelper(){try{this.helper=await u.helper.status()}catch{this.helper=void 0}}render(){return r`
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
                  ${this.scanned.map(e=>r`<dt>${e.type}</dt>
                      <dd class="mono">${e.fingerprint}</dd>`)}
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
        ${this.certificates?.map(e=>this.certificate(e))}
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

      <psm-ai-settings></psm-ai-settings>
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
        ${this.renderHelperNews()}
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
    `}renderMachines(e){return r`
      <div class="card">
        <h2>Other machines</h2>
        <p class="hint">
          An integration can run on another machine, next to the device it is for: a Bluetooth or
          serial adapter in the garage, say. Home Assistant shows it as if it were here.
        </p>
        ${e.machines.map(t=>this.machine(t,e.home_assistant))}
        <h4>Add one</h4>
        <p class="hint" style="margin:0 0 8px">
          It needs Docker. Start this there, and it shows a code (with
          <code>docker logs psm-agent</code>):
        </p>
        ${e.command?r`<textarea readonly rows="5" @focus=${t=>t.target.select()}>
${e.command}</textarea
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
              <input name="port" type="number" min="1" max="65535" value=${String(e.port)} />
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
    `}machine(e,t){const s=e.home_assistant&&e.home_assistant!==t;return r`
      <div style="margin:14px 0">
        <div class="row">
          <h3 class="grow">${e.name}</h3>
          <span class="pill ${e.problem?"bad":s?"warn":"ok"}">
            ${e.problem?"does not answer":s?"other version":"ready"}
          </span>
          <button
            class="small"
            ?disabled=${this.busy||e.used_by.length>0}
            title=${e.used_by.length?`${e.used_by.join(", ")} runs there`:""}
            @click=${()=>this.onForget(e)}
          >
            Remove
          </button>
        </div>
        <p class="hint" style="margin:2px 0 0">
          ${e.address}:${e.port}${e.used_by.length?`, runs ${e.used_by.join(", ")}`:""}
          ${e.problem?r`<br />${e.problem}`:l}
          ${s?r`<br />It has Home Assistant ${e.home_assistant} and needs ${t}, the same
                as here. Remove the container there and start it again with the command below. It
                stays paired.`:l}
        </p>
      </div>
    `}onPair(e){e.preventDefault();const t=e.target,s=new FormData(t),n=i=>String(s.get(i)??"").trim();this.run(async()=>{const i=n("name");this.machines=await u.machines.pair({name:i,address:n("address"),port:Number(n("port")),code:n("code")}),this.notice=`${i} is paired. Choose it in the details of an integration.`,t.reset()})}onForget(e){this.run(async()=>{this.machines=await u.machines.forget(e.name),this.notice=`Removed ${e.name}`})}certificate(e){const t=new Date(e.not_after),s=t.getTime()-Date.now()<60*864e5;return r`
      <div style="margin:14px 0">
        <h3>${e.title}</h3>
        <dl style="margin-top:8px">
          <dt>Fingerprint</dt>
          <dd class="mono" style="overflow-wrap:anywhere">${e.fingerprint}</dd>
          <dt>Valid until</dt>
          <dd>${t.toLocaleDateString()}${s?" (soon)":l}</dd>
          <dt>Home Assistant</dt>
          <dd>
            ${e.trusted===null?"will trust it once the helper is up to date and has started":e.trusted?"trusts it":"does not trust it, see its log"}
          </dd>
        </dl>
        <div class="actions">
          ${this.removing===e.fingerprint?r`<button
                  class="danger"
                  ?disabled=${this.busy}
                  @click=${()=>this.onRemoveCertificate(e)}
                >
                  Remove ${e.title}
                </button>
                <button @click=${()=>this.removing=""}>Keep it</button>`:r`<button ?disabled=${this.busy} @click=${()=>this.removing=e.fingerprint}>
                Remove
              </button>`}
        </div>
      </div>
    `}onCertificate(e){e.preventDefault();const t=e.target,s=String(new FormData(t).get("pem")??"");this.run(async()=>{const n=new Set(this.certificates?.map(a=>a.fingerprint));this.certificates=await u.certificates.add(s);const i=this.certificates.filter(a=>!n.has(a.fingerprint));this.notice=i.length?`Added ${i.map(a=>a.title).join(", ")}`:"That one was here already",t.reset()})}onRemoveCertificate(e){this.run(async()=>{this.certificates=await u.certificates.remove(e.fingerprint),this.removing="",this.notice=`Removed ${e.title}. Home Assistant stops trusting it at its next start.`})}async run(e){this.busy=!0,this.error="",this.notice="";try{await e()}catch(t){this.error=t instanceof x?t.message:String(t)}finally{this.busy=!1}}onScan(e){e.preventDefault();const t=new FormData(e.target),s=String(t.get("host")??"").trim(),n=Number(t.get("port")??22);this.run(async()=>{const i=await u.hosts.scan(s,n);this.scanned=i.keys,this.scannedHost=`${i.host}:${i.port}`})}onTrust(){this.run(async()=>{const e=await u.hosts.trust(this.scanned.map(t=>t.line));this.notice=`Added ${e.added} host ${e.added===1?"key":"keys"}`,this.scanned=[]})}helperText(){const e=this.helper;if(!e)return"Checking…";switch(e.state){case"active":return`Active (helper ${e.running_version}).`;case"restart_needed":return"Installed. Restart Home Assistant once to start it.";case"outdated":return`Active (helper ${e.running_version}); version ${e.bundled_version} is available.`;default:return"Not installed: integrations run inside Home Assistant, and their updates need a restart."}}renderHelperNews(){const e=this.helper;if(!e)return l;const t=e.review&&!e.review.known?e.review:null;return r`
      ${e.missing.length?r`<div class="banner bad">
            Does not work with this version of Home Assistant:
            <ul style="margin:4px 0 0; padding-left:18px">
              ${e.missing.map(s=>r`<li>${s}</li>`)}
            </ul>
          </div>`:l}
      ${e.inside.length?r`<div class="banner warn">
            ${e.inside.join(", ")}: inside Home Assistant until the next version of it or of the
            helper, where nothing limits what they do.
          </div>`:l}
      ${t?r`<div class="banner warn">
            What integrations may use of Home Assistant was reviewed for
            ${t.made_for.join(" and ")}, and this is ${t.home_assistant}.
            ${t.changed?r`The code behind ${t.changed} of the reviewed functions and actions has
                  changed since. They go on working.`:l}
            What is new in it stays refused until an update of this add-on, or until you allow it.
          </div>`:l}
    `}onInstallHelper(){this.run(async()=>{this.helper=await u.helper.install(),this.notice="Helper installed. Restart Home Assistant once to start it."})}onRestart(){this.run(async()=>{await u.core.restart(),this.notice="Restart requested. Home Assistant will be unreachable for a moment."})}};C.styles=[O,T];H([v({attribute:!1})],C.prototype,"info",2);H([h()],C.prototype,"busy",2);H([h()],C.prototype,"error",2);H([h()],C.prototype,"notice",2);H([h()],C.prototype,"scanned",2);H([h()],C.prototype,"scannedHost",2);H([h()],C.prototype,"helper",2);H([h()],C.prototype,"certificates",2);H([h()],C.prototype,"removing",2);H([h()],C.prototype,"machines",2);C=H([k("psm-settings-view")],C);var Bs=Object.defineProperty,Vs=Object.getOwnPropertyDescriptor,me=(e,t,s,n)=>{for(var i=n>1?void 0:n?Vs(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Bs(t,s,i),i};let K=class extends w{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.mode="none"}render(){return r`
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
    `}renderConfigured(){const{unlocked:e,retry_after:t,failed_attempts:s,kdf_n:n}=this.status;return r`
      <div class="card">
        <div class="row">
          <h2 class="grow">Vault</h2>
          <span class="pill ${e?"ok":"warn"}">${e?"unlocked":"locked"}</span>
        </div>
        <p class="hint">
          ${e?"Protected credentials are available until the add-on restarts.":"Protected repositories cannot be reached until you unlock."}
        </p>

        ${e?this.renderUnlocked():this.renderUnlock(t,s)}

        <dl style="margin-top:16px">
          <dt>Key derivation</dt>
          <dd>scrypt, cost ${n??"unknown"}</dd>
          <dt>Auto lock</dt>
          <dd>
            ${this.status.auto_lock_minutes>0?`after ${this.status.auto_lock_minutes} idle minutes`:"disabled"}
          </dd>
        </dl>
      </div>
      ${this.mode==="change"?this.renderChange():l}
      ${this.mode==="remove"?this.renderRemove():l}
    `}renderUnlock(e,t){return r`
      <form @submit=${this.onUnlock}>
        <label>
          <span>Passphrase</span>
          <input name="passphrase" type="password" autocomplete="current-password" required />
        </label>
        ${e>0?r`<div class="banner warn">
              ${t} failed ${t===1?"attempt":"attempts"}. Wait
              ${Math.ceil(e)}s before trying again.
            </div>`:l}
        <div class="actions">
          <button class="primary" ?disabled=${this.busy||e>0} type="submit">Unlock</button>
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
    `}async run(e,t){this.busy=!0,this.error="",this.notice="";try{const s=await e();this.notice=t,this.mode="none",this.dispatchEvent(new CustomEvent("vault-changed",{detail:s,bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof x?s.message:String(s),this.dispatchEvent(new CustomEvent("vault-refresh",{bubbles:!0,composed:!0}))}finally{this.busy=!1}}onCreate(e){e.preventDefault();const t=e.target,s=new FormData(t),n=String(s.get("passphrase")??"");if(n!==String(s.get("confirm")??"")){this.error="The two passphrases do not match";return}this.run(()=>u.vault.setPassphrase(n),"Passphrase set, vault unlocked")}onUnlock(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>u.vault.unlock(String(t.get("passphrase")??"")),"Vault unlocked")}onLock(){this.run(()=>u.vault.lock(),"Vault locked")}onChange(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>u.vault.change(String(t.get("current")??""),String(t.get("next")??"")),"Passphrase changed")}onRemove(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>u.vault.remove(String(t.get("passphrase")??"")),"Passphrase removed")}};K.styles=[O,T];me([v({attribute:!1})],K.prototype,"status",2);me([h()],K.prototype,"busy",2);me([h()],K.prototype,"error",2);me([h()],K.prototype,"notice",2);me([h()],K.prototype,"mode",2);K=me([k("psm-vault-view")],K);var Gs=Object.defineProperty,Ys=Object.getOwnPropertyDescriptor,oe=(e,t,s,n)=>{for(var i=n>1?void 0:n?Ys(t,s):t,a=e.length-1,o;a>=0;a--)(o=e[a])&&(i=(n?o(t,s,i):o(i))||i);return n&&i&&Gs(t,s,i),i};const Ks=[["repos","Extensions"],["permissions","Permissions"],["credentials","Credentials"],["vault","Vault"],["settings","Settings"]],Js=W`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--psm-bg);
    color: var(--psm-fg);
    font: 14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  .page {
    max-width: 1080px;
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
`;let F=class extends w{constructor(){super(...arguments),this.tab="repos",this.credentials=[],this.fatal=""}connectedCallback(){super.connectedCallback(),this.bootstrap(),this.addEventListener("vault-changed",e=>{this.status=e.detail,this.loadCredentials()}),this.addEventListener("go",e=>{const t=e.detail;this.tab=t.page==="permissions"?"permissions":"repos",this.at=t.page==="extension"||t.page==="review"?t:void 0,window.scrollTo(0,0)}),this.addEventListener("vault-refresh",()=>{this.loadStatus()}),this.addEventListener("credentials-changed",()=>{this.loadCredentials()})}render(){if(this.fatal)return r`<div class="page"><div class="banner bad">${this.fatal}</div></div>`;if(!this.status)return r`<div class="page"><div class="empty">Loading…</div></div>`;const e=this.status.passphrase_set&&!this.status.unlocked;return r`
      <div class="page">
        <h1>Private Sources</h1>
        <nav>
          ${Ks.map(([t,s])=>r`
              <button class="tab ${this.tab===t?"active":""}" @click=${()=>{this.tab=t,this.at=void 0}}>
                ${s}
                ${t==="vault"&&this.status?.passphrase_set?r`<span class="dot ${this.status.unlocked?"ok":"warn"}"></span>`:l}
              </button>
            `)}
        </nav>

        ${e&&this.tab!=="vault"?r`<div class="banner warn">
              The vault is locked. Protected repositories cannot be reached until you unlock it on
              the Vault tab.
            </div>`:l}

        <main>${this.renderTab()}</main>
      </div>
    `}renderTab(){const e=this.status;switch(this.tab){case"vault":return r`<psm-vault-view .status=${e}></psm-vault-view>`;case"credentials":return r`<psm-credentials-view .status=${e}></psm-credentials-view>`;case"permissions":return r`<psm-permissions-view></psm-permissions-view>`;case"settings":return r`<psm-settings-view .info=${this.info}></psm-settings-view>`;default:return this.renderExtensions()}}renderExtensions(){const e=this.at;return e?.page==="extension"?r`<psm-extension-view
        .rid=${e.id}
        .tab=${e.tab??"permissions"}
        .said=${e.notice??""}
        .credentials=${this.credentials}
      ></psm-extension-view>`:e?.page==="review"?r`<psm-review-view .rid=${e.id} .ref=${e.ref} .inside=${e.inside??!1}></psm-review-view>`:r`<psm-repos-view .credentials=${this.credentials}></psm-repos-view>`}async bootstrap(){this.applyTheme();try{const[e,t]=await Promise.all([u.info(),u.vault.status()]);this.info=e,this.status=t,await this.loadCredentials()}catch(e){this.fatal=e instanceof x?e.message:String(e)}}async applyTheme(){const e=window.matchMedia("(prefers-color-scheme: dark)").matches;try{const t=await u.theme(e),s=document.documentElement;for(const[n,i]of Object.entries(t.variables))s.style.setProperty(`--${n}`,i)}catch{}}async loadStatus(){try{this.status=await u.vault.status()}catch{}}async loadCredentials(){try{this.credentials=await u.credentials.list()}catch{this.credentials=[]}}};F.styles=[O,T,Js];oe([h()],F.prototype,"tab",2);oe([h()],F.prototype,"at",2);oe([h()],F.prototype,"status",2);oe([h()],F.prototype,"info",2);oe([h()],F.prototype,"credentials",2);oe([h()],F.prototype,"fatal",2);F=oe([k("psm-app")],F);
