(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const a of document.querySelectorAll('link[rel="modulepreload"]'))i(a);new MutationObserver(a=>{for(const n of a)if(n.type==="childList")for(const o of n.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&i(o)}).observe(document,{childList:!0,subtree:!0});function s(a){const n={};return a.integrity&&(n.integrity=a.integrity),a.referrerPolicy&&(n.referrerPolicy=a.referrerPolicy),a.crossOrigin==="use-credentials"?n.credentials="include":a.crossOrigin==="anonymous"?n.credentials="omit":n.credentials="same-origin",n}function i(a){if(a.ep)return;a.ep=!0;const n=s(a);fetch(a.href,n)}})();const Fe=globalThis,nt=Fe.ShadowRoot&&(Fe.ShadyCSS===void 0||Fe.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,rt=Symbol(),gt=new WeakMap;let zt=class{constructor(t,s,i){if(this._$cssResult$=!0,i!==rt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=s}get styleSheet(){let t=this.o;const s=this.t;if(nt&&t===void 0){const i=s!==void 0&&s.length===1;i&&(t=gt.get(s)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),i&&gt.set(s,t))}return t}toString(){return this.cssText}};const ps=e=>new zt(typeof e=="string"?e:e+"",void 0,rt),R=(e,...t)=>{const s=e.length===1?e[0]:t.reduce((i,a,n)=>i+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(a)+e[n+1],e[0]);return new zt(s,e,rt)},us=(e,t)=>{if(nt)e.adoptedStyleSheets=t.map(s=>s instanceof CSSStyleSheet?s:s.styleSheet);else for(const s of t){const i=document.createElement("style"),a=Fe.litNonce;a!==void 0&&i.setAttribute("nonce",a),i.textContent=s.cssText,e.appendChild(i)}},ft=nt?e=>e:e=>e instanceof CSSStyleSheet?(t=>{let s="";for(const i of t.cssRules)s+=i.cssText;return ps(s)})(e):e;const{is:ms,defineProperty:gs,getOwnPropertyDescriptor:fs,getOwnPropertyNames:$s,getOwnPropertySymbols:bs,getPrototypeOf:vs}=Object,Ve=globalThis,$t=Ve.trustedTypes,ws=$t?$t.emptyScript:"",ys=Ve.reactiveElementPolyfillSupport,Pe=(e,t)=>e,ze={toAttribute(e,t){switch(t){case Boolean:e=e?ws:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let s=e;switch(t){case Boolean:s=e!==null;break;case Number:s=e===null?null:Number(e);break;case Object:case Array:try{s=JSON.parse(e)}catch{s=null}}return s}},ot=(e,t)=>!ms(e,t),bt={attribute:!0,type:String,converter:ze,reflect:!1,useDefault:!1,hasChanged:ot};Symbol.metadata??=Symbol("metadata"),Ve.litPropertyMetadata??=new WeakMap;let ke=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,s=bt){if(s.state&&(s.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((s=Object.create(s)).wrapped=!0),this.elementProperties.set(t,s),!s.noAccessor){const i=Symbol(),a=this.getPropertyDescriptor(t,i,s);a!==void 0&&gs(this.prototype,t,a)}}static getPropertyDescriptor(t,s,i){const{get:a,set:n}=fs(this.prototype,t)??{get(){return this[s]},set(o){this[s]=o}};return{get:a,set(o){const d=a?.call(this);n?.call(this,o),this.requestUpdate(t,d,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??bt}static _$Ei(){if(this.hasOwnProperty(Pe("elementProperties")))return;const t=vs(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(Pe("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Pe("properties"))){const s=this.properties,i=[...$s(s),...bs(s)];for(const a of i)this.createProperty(a,s[a])}const t=this[Symbol.metadata];if(t!==null){const s=litPropertyMetadata.get(t);if(s!==void 0)for(const[i,a]of s)this.elementProperties.set(i,a)}this._$Eh=new Map;for(const[s,i]of this.elementProperties){const a=this._$Eu(s,i);a!==void 0&&this._$Eh.set(a,s)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const s=[];if(Array.isArray(t)){const i=new Set(t.flat(1/0).reverse());for(const a of i)s.unshift(ft(a))}else t!==void 0&&s.push(ft(t));return s}static _$Eu(t,s){const i=s.attribute;return i===!1?void 0:typeof i=="string"?i:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){const t=new Map,s=this.constructor.elementProperties;for(const i of s.keys())this.hasOwnProperty(i)&&(t.set(i,this[i]),delete this[i]);t.size>0&&(this._$Ep=t)}createRenderRoot(){const t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return us(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,s,i){this._$AK(t,i)}_$ET(t,s){const i=this.constructor.elementProperties.get(t),a=this.constructor._$Eu(t,i);if(a!==void 0&&i.reflect===!0){const n=(i.converter?.toAttribute!==void 0?i.converter:ze).toAttribute(s,i.type);this._$Em=t,n==null?this.removeAttribute(a):this.setAttribute(a,n),this._$Em=null}}_$AK(t,s){const i=this.constructor,a=i._$Eh.get(t);if(a!==void 0&&this._$Em!==a){const n=i.getPropertyOptions(a),o=typeof n.converter=="function"?{fromAttribute:n.converter}:n.converter?.fromAttribute!==void 0?n.converter:ze;this._$Em=a;const d=o.fromAttribute(s,n.type);this[a]=d??this._$Ej?.get(a)??d,this._$Em=null}}requestUpdate(t,s,i,a=!1,n){if(t!==void 0){const o=this.constructor;if(a===!1&&(n=this[t]),i??=o.getPropertyOptions(t),!((i.hasChanged??ot)(n,s)||i.useDefault&&i.reflect&&n===this._$Ej?.get(t)&&!this.hasAttribute(o._$Eu(t,i))))return;this.C(t,s,i)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,s,{useDefault:i,reflect:a,wrapped:n},o){i&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,o??s??this[t]),n!==!0||o!==void 0)||(this._$AL.has(t)||(this.hasUpdated||i||(s=void 0),this._$AL.set(t,s)),a===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(s){Promise.reject(s)}const t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[a,n]of this._$Ep)this[a]=n;this._$Ep=void 0}const i=this.constructor.elementProperties;if(i.size>0)for(const[a,n]of i){const{wrapped:o}=n,d=this[a];o!==!0||this._$AL.has(a)||d===void 0||this.C(a,void 0,n,d)}}let t=!1;const s=this._$AL;try{t=this.shouldUpdate(s),t?(this.willUpdate(s),this._$EO?.forEach(i=>i.hostUpdate?.()),this.update(s)):this._$EM()}catch(i){throw t=!1,this._$EM(),i}t&&this._$AE(s)}willUpdate(t){}_$AE(t){this._$EO?.forEach(s=>s.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(s=>this._$ET(s,this[s])),this._$EM()}updated(t){}firstUpdated(t){}};ke.elementStyles=[],ke.shadowRootOptions={mode:"open"},ke[Pe("elementProperties")]=new Map,ke[Pe("finalized")]=new Map,ys?.({ReactiveElement:ke}),(Ve.reactiveElementVersions??=[]).push("2.1.2");const lt=globalThis,vt=e=>e,Be=lt.trustedTypes,wt=Be?Be.createPolicy("lit-html",{createHTML:e=>e}):void 0,Bt="$lit$",oe=`lit$${Math.random().toFixed(9).slice(2)}$`,qt="?"+oe,ks=`<${qt}>`,be=document,He=()=>be.createComment(""),Ne=e=>e===null||typeof e!="object"&&typeof e!="function",dt=Array.isArray,xs=e=>dt(e)||typeof e?.[Symbol.iterator]=="function",Ze=`[ 	
\f\r]`,Ee=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,yt=/-->/g,kt=/>/g,ge=RegExp(`>|${Ze}(?:([^\\s"'>=/]+)(${Ze}*=${Ze}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),xt=/'/g,_t=/"/g,Vt=/^(?:script|style|textarea|title)$/i,Gt=e=>(t,...s)=>({_$litType$:e,strings:t,values:s}),r=Gt(1),le=Gt(2),J=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),At=new WeakMap,$e=be.createTreeWalker(be,129);function Yt(e,t){if(!dt(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return wt!==void 0?wt.createHTML(t):t}const _s=(e,t)=>{const s=e.length-1,i=[];let a,n=t===2?"<svg>":t===3?"<math>":"",o=Ee;for(let d=0;d<s;d++){const h=e[d];let u,f,g=-1,T=0;for(;T<h.length&&(o.lastIndex=T,f=o.exec(h),f!==null);)T=o.lastIndex,o===Ee?f[1]==="!--"?o=yt:f[1]!==void 0?o=kt:f[2]!==void 0?(Vt.test(f[2])&&(a=RegExp("</"+f[2],"g")),o=ge):f[3]!==void 0&&(o=ge):o===ge?f[0]===">"?(o=a??Ee,g=-1):f[1]===void 0?g=-2:(g=o.lastIndex-f[2].length,u=f[1],o=f[3]===void 0?ge:f[3]==='"'?_t:xt):o===_t||o===xt?o=ge:o===yt||o===kt?o=Ee:(o=ge,a=void 0);const z=o===ge&&e[d+1].startsWith("/>")?" ":"";n+=o===Ee?h+ks:g>=0?(i.push(u),h.slice(0,g)+Bt+h.slice(g)+oe+z):h+oe+(g===-2?d:z)}return[Yt(e,n+(e[s]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),i]};class De{constructor({strings:t,_$litType$:s},i){let a;this.parts=[];let n=0,o=0;const d=t.length-1,h=this.parts,[u,f]=_s(t,s);if(this.el=De.createElement(u,i),$e.currentNode=this.el.content,s===2||s===3){const g=this.el.content.firstChild;g.replaceWith(...g.childNodes)}for(;(a=$e.nextNode())!==null&&h.length<d;){if(a.nodeType===1){if(a.hasAttributes())for(const g of a.getAttributeNames())if(g.endsWith(Bt)){const T=f[o++],z=a.getAttribute(g).split(oe),X=/([.?@])?(.*)/.exec(T);h.push({type:1,index:n,name:X[2],strings:z,ctor:X[1]==="."?Ss:X[1]==="?"?Cs:X[1]==="@"?Ts:Ge}),a.removeAttribute(g)}else g.startsWith(oe)&&(h.push({type:6,index:n}),a.removeAttribute(g));if(Vt.test(a.tagName)){const g=a.textContent.split(oe),T=g.length-1;if(T>0){a.textContent=Be?Be.emptyScript:"";for(let z=0;z<T;z++)a.append(g[z],He()),$e.nextNode(),h.push({type:2,index:++n});a.append(g[T],He())}}}else if(a.nodeType===8)if(a.data===qt)h.push({type:2,index:n});else{let g=-1;for(;(g=a.data.indexOf(oe,g+1))!==-1;)h.push({type:7,index:n}),g+=oe.length-1}n++}}static createElement(t,s){const i=be.createElement("template");return i.innerHTML=t,i}}function Ae(e,t,s=e,i){if(t===J)return t;let a=i!==void 0?s._$Co?.[i]:s._$Cl;const n=Ne(t)?void 0:t._$litDirective$;return a?.constructor!==n&&(a?._$AO?.(!1),n===void 0?a=void 0:(a=new n(e),a._$AT(e,s,i)),i!==void 0?(s._$Co??=[])[i]=a:s._$Cl=a),a!==void 0&&(t=Ae(e,a._$AS(e,t.values),a,i)),t}class As{constructor(t,s){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=s}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:s},parts:i}=this._$AD,a=(t?.creationScope??be).importNode(s,!0);$e.currentNode=a;let n=$e.nextNode(),o=0,d=0,h=i[0];for(;h!==void 0;){if(o===h.index){let u;h.type===2?u=new Le(n,n.nextSibling,this,t):h.type===1?u=new h.ctor(n,h.name,h.strings,this,t):h.type===6&&(u=new Es(n,this,t)),this._$AV.push(u),h=i[++d]}o!==h?.index&&(n=$e.nextNode(),o++)}return $e.currentNode=be,a}p(t){let s=0;for(const i of this._$AV)i!==void 0&&(i.strings!==void 0?(i._$AI(t,i,s),s+=i.strings.length-2):i._$AI(t[s])),s++}}class Le{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,s,i,a){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=t,this._$AB=s,this._$AM=i,this.options=a,this._$Cv=a?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode;const s=this._$AM;return s!==void 0&&t?.nodeType===11&&(t=s.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,s=this){t=Ae(this,t,s),Ne(t)?t===l||t==null||t===""?(this._$AH!==l&&this._$AR(),this._$AH=l):t!==this._$AH&&t!==J&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):xs(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==l&&Ne(this._$AH)?this._$AA.nextSibling.data=t:this.T(be.createTextNode(t)),this._$AH=t}$(t){const{values:s,_$litType$:i}=t,a=typeof i=="number"?this._$AC(t):(i.el===void 0&&(i.el=De.createElement(Yt(i.h,i.h[0]),this.options)),i);if(this._$AH?._$AD===a)this._$AH.p(s);else{const n=new As(a,this),o=n.u(this.options);n.p(s),this.T(o),this._$AH=n}}_$AC(t){let s=At.get(t.strings);return s===void 0&&At.set(t.strings,s=new De(t)),s}k(t){dt(this._$AH)||(this._$AH=[],this._$AR());const s=this._$AH;let i,a=0;for(const n of t)a===s.length?s.push(i=new Le(this.O(He()),this.O(He()),this,this.options)):i=s[a],i._$AI(n),a++;a<s.length&&(this._$AR(i&&i._$AB.nextSibling,a),s.length=a)}_$AR(t=this._$AA.nextSibling,s){for(this._$AP?.(!1,!0,s);t!==this._$AB;){const i=vt(t).nextSibling;vt(t).remove(),t=i}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}}class Ge{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,s,i,a,n){this.type=1,this._$AH=l,this._$AN=void 0,this.element=t,this.name=s,this._$AM=a,this.options=n,i.length>2||i[0]!==""||i[1]!==""?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=l}_$AI(t,s=this,i,a){const n=this.strings;let o=!1;if(n===void 0)t=Ae(this,t,s,0),o=!Ne(t)||t!==this._$AH&&t!==J,o&&(this._$AH=t);else{const d=t;let h,u;for(t=n[0],h=0;h<n.length-1;h++)u=Ae(this,d[i+h],s,h),u===J&&(u=this._$AH[h]),o||=!Ne(u)||u!==this._$AH[h],u===l?t=l:t!==l&&(t+=(u??"")+n[h+1]),this._$AH[h]=u}o&&!a&&this.j(t)}j(t){t===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}}class Ss extends Ge{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===l?void 0:t}}class Cs extends Ge{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==l)}}class Ts extends Ge{constructor(t,s,i,a,n){super(t,s,i,a,n),this.type=5}_$AI(t,s=this){if((t=Ae(this,t,s,0)??l)===J)return;const i=this._$AH,a=t===l&&i!==l||t.capture!==i.capture||t.once!==i.once||t.passive!==i.passive,n=t!==l&&(i===l||a);a&&this.element.removeEventListener(this.name,this,i),n&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}}class Es{constructor(t,s,i){this.element=t,this.type=6,this._$AN=void 0,this._$AM=s,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(t){Ae(this,t)}}const Ps=lt.litHtmlPolyfillSupport;Ps?.(De,Le),(lt.litHtmlVersions??=[]).push("3.3.3");const Os=(e,t,s)=>{const i=s?.renderBefore??t;let a=i._$litPart$;if(a===void 0){const n=s?.renderBefore??null;i._$litPart$=a=new Le(t.insertBefore(He(),n),n,void 0,s??{})}return a._$AI(e),a};const ht=globalThis;let w=class extends ke{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const s=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=Os(s,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return J}};w._$litElement$=!0,w.finalized=!0,ht.litElementHydrateSupport?.({LitElement:w});const Is=ht.litElementPolyfillSupport;Is?.({LitElement:w});(ht.litElementVersions??=[]).push("4.2.2");const y=e=>(t,s)=>{s!==void 0?s.addInitializer(()=>{customElements.define(e,t)}):customElements.define(e,t)};const Rs={attribute:!0,type:String,converter:ze,reflect:!1,hasChanged:ot},Hs=(e=Rs,t,s)=>{const{kind:i,metadata:a}=s;let n=globalThis.litPropertyMetadata.get(a);if(n===void 0&&globalThis.litPropertyMetadata.set(a,n=new Map),i==="setter"&&((e=Object.create(e)).wrapped=!0),n.set(s.name,e),i==="accessor"){const{name:o}=s;return{set(d){const h=t.get.call(this);t.set.call(this,d),this.requestUpdate(o,h,e,!0,d)},init(d){return d!==void 0&&this.C(o,void 0,e,d),d}}}if(i==="setter"){const{name:o}=s;return function(d){const h=this[o];t.call(this,d),this.requestUpdate(o,h,e,!0,d)}}throw Error("Unsupported decorator location: "+i)};function b(e){return(t,s)=>typeof s=="object"?Hs(e,t,s):((i,a,n)=>{const o=a.hasOwnProperty(n);return a.constructor.createProperty(n,i),o?Object.getOwnPropertyDescriptor(a,n):void 0})(e,t,s)}function c(e){return b({...e,state:!0,attribute:!1})}const Ns=(e,t,s)=>(s.configurable=!0,s.enumerable=!0,Reflect.decorate&&typeof t!="object"&&Object.defineProperty(e,t,s),s);function ue(e,t){return(s,i,a)=>{const n=o=>o.renderRoot?.querySelector(e)??null;return Ns(s,i,{get(){return n(this)}})}}const ye={ATTRIBUTE:1,PROPERTY:3,BOOLEAN_ATTRIBUTE:4},Kt=e=>(...t)=>({_$litDirective$:e,values:t});let Zt=class{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,s,i){this._$Ct=t,this._$AM=s,this._$Ci=i}_$AS(t,s){return this.update(t,s)}update(t,s){return this.render(...s)}};const Ds=e=>e.strings===void 0,Ms={},Jt=(e,t=Ms)=>e._$AH=t;const St=Kt(class extends Zt{constructor(){super(...arguments),this.key=l}render(e,t){return this.key=e,t}update(e,[t,s]){return t!==this.key&&(Jt(e),this.key=t),s}});class v extends Error{constructor(t,s,i,a){super(i),this.status=t,this.code=s,this.detail=a,this.name="ApiError"}}let Ct=!1;function Tt(e){e!==Ct&&(Ct=e,window.dispatchEvent(new CustomEvent("psm-away",{detail:e})))}async function js(e,t,s){for(let i=0;;i++){let a="";try{const n=await fetch(e,{method:t,headers:{"Content-Type":"application/json"},body:s===void 0?void 0:JSON.stringify(s)}),o=await n.text();if(![502,503,504].includes(n.status)||o.startsWith("{"))return Tt(!1),[n,o];a=n.statusText}catch(n){a=String(n)}if(Tt(!0),t!=="GET"||i>60)throw new v(0,"Away",t==="GET"?"Home Assistant does not answer":"Home Assistant did not answer, so it is not known whether this was done. Look again in a minute",i>60?a:void 0);await new Promise(n=>setTimeout(n,Math.min(500*(i+1),3e3)))}}async function m(e,t="GET",s){const[i,a]=await js(e,t,s);let n={};if(a)try{n=JSON.parse(a)}catch{n={error:a.slice(0,200)}}if(!i.ok)throw new v(i.status,String(n.code??"Error"),String(n.error??i.statusText),n.detail?String(n.detail):void 0);return n}function ee(e){const t=Object.entries(e).filter(s=>!!s[1]);return new URLSearchParams(t).toString()}async function Et(e,t,s,i=!1){const a=new URLSearchParams({...t?{ref:t}:{},...i?{quick:"1"}:{}});for(;;){const n=await m(`api/repos/${e}/review?${a}`);if(!("reading"in n))return n;s?.(n.reading),await new Promise(o=>setTimeout(o,300))}}const p={info:()=>m("api/info"),theme:e=>m(`api/theme?dark=${e?1:0}`),vault:{status:()=>m("api/vault"),setPassphrase:e=>m("api/vault/passphrase","POST",{passphrase:e}),change:(e,t)=>m("api/vault/passphrase","PUT",{current:e,new:t}),remove:e=>m("api/vault/passphrase","DELETE",{passphrase:e}),unlock:e=>m("api/vault/unlock","POST",{passphrase:e}),lock:()=>m("api/vault/lock","POST"),recoveryCode:()=>m("api/vault/recovery-code","POST"),recover:e=>m("api/vault/recover","POST",{code:e})},credentials:{list:()=>m("api/credentials"),create:e=>m("api/credentials","POST",e),remove:e=>m(`api/credentials/${e}`,"DELETE"),rotate:e=>m(`api/credentials/${e}/rotate`,"POST"),rename:(e,t)=>m(`api/credentials/${e}/label`,"PUT",{label:t}),setTier:(e,t)=>m(`api/credentials/${e}/tier`,"PUT",{tier:t}),test:(e,t)=>m(`api/credentials/${e}/test`,"POST",{url:t})},repos:{list:()=>m("api/repos"),add:e=>m("api/repos","POST",e),patch:(e,t)=>m(`api/repos/${e}`,"PATCH",t),remove:(e,t=!1)=>m(`api/repos/${e}?entries=${t?1:0}`,"DELETE"),refs:e=>m(`api/repos/${e}/refs`),releases:e=>m(`api/repos/${e}/releases`),refresh:e=>m(`api/repos/${e}/refresh`,"POST"),install:(e,t,s,i=!1)=>m(`api/repos/${e}/install`,"POST",{ref:t,access:s,quick:i}),review:(e,t,s)=>Et(e,t,s),prepare:(e,t,s)=>Et(e,t,s,!0),setOwn:(e,t)=>m(`api/repos/${e}/own`,"PUT",{own:t}),process:e=>m(`api/repos/${e}/process`),processes:()=>m("api/processes"),allow:(e,t)=>m(`api/repos/${e}/allow`,"POST",{allowed_by:t}),refuse:(e,t,s=!0)=>m(`api/repos/${e}/refuse`,"POST",{names:t,refused:s}),permissions:e=>m(`api/repos/${e}/permissions`),source:(e,t,s)=>m(`api/repos/${e}/source?${ee({file:t.file,package:t.package,ref:s})}`),report:(e,t,s)=>m(`api/repos/${e}/report?${ee({ref:t,finding:s})}`),ai:(e,t)=>m(`api/repos/${e}/ai?${ee({ref:t})}`),beginAi:(e,t)=>m(`api/repos/${e}/ai?${ee({ref:t})}`,"POST"),pauseAi:(e,t)=>m(`api/repos/${e}/ai/pause?${ee({ref:t})}`,"POST"),diagnostics:(e,t)=>m(`api/repos/${e}/diagnostics?${ee({ref:t})}`),entries:e=>m(`api/repos/${e}/entries`),setAccess:(e,t)=>m(`api/repos/${e}/access`,"PUT",t),setMachine:(e,t)=>m(`api/repos/${e}/machine`,"PUT",{machine:t}),uninstall:(e,t=!1)=>m(`api/repos/${e}/uninstall`,"POST",{entries:t}),addException:(e,t,s)=>m(`api/repos/${e}/age-exceptions`,"POST",{sha:t,note:s}),removeException:(e,t)=>m(`api/repos/${e}/age-exceptions/${t}`,"DELETE")},access:()=>m("api/access"),choices:()=>m("api/access/choices"),history:()=>m("api/access/history"),permissions:()=>m("api/permissions"),ai:{settings:()=>m("api/ai"),save:e=>m("api/ai","PUT",e),models:(e,t)=>m("api/ai/models","POST",{url:e,key:t})},usage:{about:()=>m("api/usage"),over:(e,t)=>m(`api/usage/${encodeURIComponent(e)}?${ee({range:t})}`)},errors:{about:()=>m("api/errors"),known:e=>m(`api/errors/${encodeURIComponent(e)}/known`,"POST",{})},ahead:{about:()=>m("api/ahead"),save:e=>m("api/ahead","PUT",e),go:(e,t)=>m(`api/ahead/${e}`,"POST",{do:t}),details:e=>m(`api/ahead/${e}`),difference:(e,t)=>m(`api/ahead/${e}/difference?${ee({name:t})}`),report:(e,t=!1)=>m(`api/ahead/${e}/report?${ee({all:t?"1":void 0})}`)},machines:{list:()=>m("api/machines"),pair:e=>m("api/machines","POST",e),forget:e=>m(`api/machines/${encodeURIComponent(e)}`,"DELETE")},hacs:{list:()=>m("api/hacs"),takeOver:e=>m(`api/hacs/${encodeURIComponent(e)}/take-over`,"POST")},certificates:{list:()=>m("api/certificates"),add:e=>m("api/certificates","POST",{pem:e}),remove:e=>m(`api/certificates/${e}`,"DELETE")},hosts:{scan:(e,t=22)=>m("api/hosts/scan","POST",{host:e,port:t}),trust:e=>m("api/hosts/trust","POST",{lines:e})},updates:{check:()=>m("api/updates/check","POST")},core:{restart:()=>m("api/core/restart","POST")},helper:{status:()=>m("api/helper"),install:()=>m("api/helper/install","POST")}},A=R`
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
`,S=R`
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
  .version {
    font-size: 13px;
    font-weight: 400;
    color: var(--psm-muted);
  }
  .version .one {
    white-space: nowrap;
  }
  .version .name {
    color: var(--psm-fg);
    font-weight: 500;
  }
  .version .sha {
    font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
    font-size: 12px;
  }
  .version svg {
    width: 12px;
    height: 12px;
    margin-right: 3px;
    vertical-align: -1px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.5;
    stroke-linejoin: round;
  }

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
    border-left: 3px solid var(--psm-warn);
    color: var(--psm-fg);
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
`,me=R`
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
`;var Ls=Object.defineProperty,Us=Object.getOwnPropertyDescriptor,H=(e,t,s,i)=>{for(var a=i>1?void 0:i?Us(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&Ls(t,s,a),a};const Pt=400,fe=1600;function xe(e){const t=e.line?`:${e.line}${e.column&&e.column>1?`:${e.column}`:""}`:"";return`${e.package?`${e.package}, `:""}${e.file}${t}`}const Ws=e=>/\.(py|m?js|html?|json|ya?ml|css|svg|toml|txt|ts)$/i.test(e.file)||e.file.startsWith("source/")||/^(compiled|starts programs|opens connections|loads more code|runs Python|looks into)/.test(e.why??"");function ct(e,t){return e?.length?r`<div class="row" style="gap:4px 12px; margin-top:4px">
    ${[...new Map(e.map(s=>[xe(s),s])).values()].map(s=>Ws(s)?r`<button class="link mono" title=${s.why??"Show this line"} @click=${()=>t(s)}>
            ${xe(s)}
          </button>`:r`<span class="mono hint">${xe(s)}</span>`)}
  </div>`:l}let D=class extends w{constructor(){super(...arguments),this.heading="",this.lines=[],this.report="",this.isPrivate=!1,this.error="",this.said="",this.whole=!1,this.notes=new Map,this.file=""}async show(e,t,s){this.begin(xe(t)),this.place=t;try{this.lines=(await p.repos.source(e,t,s)).text.split(/\r?\n/),this.annotate(e,t,s)}catch(i){this.error=i instanceof v?i.message:String(i)}await this.updateComplete,this.renderRoot.querySelector(".here mark, .here")?.scrollIntoView({block:"center"})}async annotate(e,t,s){const i=await p.repos.diagnostics(e,s).catch(()=>{}),a=new Map;for(const n of i?.diagnostics??[]){if(n.data.file!==t.file||(n.data.package??null)!==(t.package??null))continue;const o=n.range.start.line+1;a.set(o,[...a.get(o)??[],n])}this.notes=a}async ask(e,t,s){this.begin(`${s?"One finding":"The whole report"}, for somebody else to look into`);try{const{text:i,private:a}=await p.repos.report(e,t,s);this.report=i,this.isPrivate=a,await this.updateComplete,await this.copy()}catch(i){this.error=i instanceof v?i.message:String(i)}}async give(e,t,s){this.begin(e),this.file=t;try{this.report=(await s).text,await this.updateComplete,await this.copy()}catch(i){this.error=i instanceof v?i.message:String(i)}}begin(e){this.heading=e,this.file="extension-review.md",this.isPrivate=!1,this.place=void 0,this.lines=[],this.report=this.error=this.said="",this.whole=!1,this.notes=new Map,this.dialog.showModal()}async copy(){const e=this.renderRoot.querySelector("textarea");try{await navigator.clipboard.writeText(this.report),this.said="Copied. Paste it into any AI, or send it to somebody."}catch{e?.select(),this.said=document.execCommand("copy")?"Copied. Paste it into any AI, or send it to somebody.":"Your browser did not allow copying. The text is selected: press Ctrl+C."}}download(){const e=document.createElement("a");e.href=URL.createObjectURL(new Blob([this.report],{type:"text/markdown"})),e.download=this.file,e.click(),URL.revokeObjectURL(e.href)}render(){return r`<dialog aria-label=${this.heading}>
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
    `}renderLines(){const e=this.place?.line??1,t=this.whole?1:Math.max(e-Pt,1),s=this.whole?this.lines.length:Math.min(e+Pt,this.lines.length),i=t>1||s<this.lines.length?r`<div class="line"><b></b><span>
            <button class="small" @click=${()=>this.whole=!0}>Show all ${this.lines.length} lines</button>
          </span></div>`:l;return r`${i}${this.lines.slice(t-1,s).map((a,n)=>{const o=t+n,d=o===this.place?.line;return r`<div class="line ${d?"here":""}"><b>${o}</b><span>${d?this.renderHere(a):a.length>fe?`${a.slice(0,300)}…`:a}${this.notes.get(o)?.map(h=>r`<div class="said of-${h.source}">
          ${h.source==="ai"?r`<b>An AI:</b> `:l}${h.message}${h.data.details?r`<span class="hint"> ${h.data.details}</span>`:l}
        </div>`)}</span></div>`})}`}renderHere(e){const t=(this.place?.column??0)-1;if(t<0)return e.length>fe?`${e.slice(0,fe)}…`:e;const s=/^[\w$]+|^[^\w\s]/.exec(e.slice(t))?.[0]??e.slice(t,t+1),i=e.length>fe?Math.max(t-fe/2,0):0,a=e.length>fe?t+fe/2:e.length;return r`${i?"…":""}${e.slice(i,t)}<mark>${s}</mark>${e.slice(t+s.length,a)}${a<e.length?"…":""}`}};D.styles=[A,S,me,R`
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
    `];H([c()],D.prototype,"heading",2);H([c()],D.prototype,"place",2);H([c()],D.prototype,"lines",2);H([c()],D.prototype,"report",2);H([c()],D.prototype,"isPrivate",2);H([c()],D.prototype,"error",2);H([c()],D.prototype,"said",2);H([c()],D.prototype,"whole",2);H([c()],D.prototype,"notes",2);H([ue("dialog")],D.prototype,"dialog",2);D=H([y("psm-code")],D);const Je=new Set(["sign-in","psm","hidden-text","talks-to-ai","obfuscated","starts-with-python","past-its-permissions","changes-code","runs-text","loads-code","opens-doors","listens-in","tried-protected","talks-aside","hidden-code","packed-code","native-no-source","native-reaches","loads-objects"]);let Me=class extends w{constructor(){super(...arguments),this.flags=[],this.fresh=!1}tell(e,t){this.dispatchEvent(new CustomEvent(e,{detail:t,bubbles:!0,composed:!0}))}render(){const e=this.flags.map(s=>({...s,places:s.places.filter(i=>!i.package)})).filter(s=>s.places.length||s.tried),t=new Map;for(const s of this.flags)for(const i of s.places){if(!i.package)continue;const a=t.get(i.package)??[],n=a.find(o=>o.name===s.name);n?n.places.push(i):a.push({...s,places:[i]}),t.set(i.package,a)}return r`
      ${e.map(s=>this.renderFlag(s))}
      ${t.size?r`<details style="margin-top:10px">
            <summary>
              <b>In the Python packages that come along: ${t.size===1?"1 package":`${t.size} packages`}</b>
            </summary>
            <p class="hint">
              Libraries do more of this for good reasons. They run with the same rights as the extension.
            </p>
            ${[...t].map(([s,i])=>r`<details class="part">
                <summary>
                  ${s}
                  <span class="hint">
                    ${i.length===1?"1 thing":`${i.length} things`}${i.some(a=>Je.has(a.name))?", look at this":""}
                  </span>
                </summary>
                ${i.map(a=>this.renderFlag(a))}
              </details>`)}
          </details>`:l}
    `}renderFlag(e){return r`<div class="perm">
      <div>
        <h3>${e.means}</h3>
        ${e.tried?r`<details>
              <summary class="hint">${e.count===1?"Once":`${e.count} times`}</summary>
              ${e.examples?.map(t=>r`<div class="mono hint">${t}</div>`)}
            </details>`:ct(e.places,t=>this.tell("show-code",t))}
      </div>
      <div class="act">
        ${e.tried?r`<span class="mark tried">Tried while running</span>`:r`<span class="mark guessed">Guessed from the code</span>`}
        ${this.fresh?r`<span class="pill ask">New</span>`:l}
        <span class="pill ${Je.has(e.name)?"bad":"plain"}">
          ${Je.has(e.name)?"Look at this":"Worth knowing"}
        </span>
        ${e.tried?l:r`<button class="small" @click=${()=>this.tell("ask-somebody",`flag:${e.name}`)}>
              Copy for an AI
            </button>`}
      </div>
    </div>`}};Me.styles=[A,S,me];H([b({attribute:!1})],Me.prototype,"flags",2);H([b({attribute:!1})],Me.prototype,"fresh",2);Me=H([y("psm-flags")],Me);var Fs=Object.defineProperty,zs=Object.getOwnPropertyDescriptor,N=(e,t,s,i)=>{for(var a=i>1?void 0:i?zs(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&Fs(t,s,a),a};const Bs=2e3,qs=8,Ot={1:["bad","Serious, it says"],2:["warn","Look at this"],3:["plain","Worth knowing"]},Vs=Array.from({length:24},(e,t)=>t),et=e=>`${String(e).padStart(2,"0")}:00`,Gs=R`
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
`;let Se=class extends w{constructor(){super(...arguments),this.error=""}connectedCallback(){super.connectedCallback(),this.load()}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this.timer)}async load(){window.clearTimeout(this.timer);try{const{settings:t,versions:s}=await p.ahead.about();this.settings=t,this.versions=s,this.error=""}catch(t){this.error=t instanceof v?t.message:String(t)}const e=this.versions?.some(t=>t.state==="comparing"||t.state==="reading"||t.at_once);this.isConnected&&(this.timer=window.setTimeout(()=>{this.load()},e?Bs:3e4))}render(){const{settings:e,versions:t}=this;return r`
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      <p class="hint" style="margin:0 2px 16px">
        When a new version of Home Assistant or its operating system is offered, its code is compared with
        the one that you have, and an AI reads what is different. So there is something to begin with when
        you decide about the update. None of this installs, allows or holds back anything: functions that are
        new stay out of reach for extensions, whatever is said here.
      </p>
      ${t?.length===0?r`<div class="card empty">Home Assistant does not say which versions there are.</div>`:t?.map(s=>r`<psm-ahead-version
              .one=${s} .settings=${e}
              .waits=${t.some(i=>i!==s&&(i.state==="comparing"||i.state==="reading"))} @went=${()=>{this.load()}}
            ></psm-ahead-version>`)}
      ${e?this.renderWhen(e):l}
    `}renderWhen(e){const t=(s,i)=>r`<select name=${s}>
      ${Vs.map(a=>r`<option value=${a} ?selected=${a===i}>${et(a)}</option>`)}
    </select>`;return r`<div class="card">
      <h2>When</h2>
      ${e.ai?l:r`<p class="hint">
            By itself this only happens with an AI, which you can set up on the Settings tab. Without one you
            can start it here, and get the list of what is different.
          </p>`}
      <form @change=${this.onSave}>
        <label class="inline">
          <input name="on" type="checkbox" .checked=${e.on} />
          <span>Look through new versions by itself</span>
        </label>
        <div class="grid2">
          <label><span>From</span>${t("from",e.from)}</label>
          <label><span>Until</span>${t("to",e.to)}</label>
        </div>
      </form>
      <p class="hint" style="margin:0">
        ${e.from===e.to?"At any time of the day.":"What is not done by then goes on in the next night."}
        The clock there says ${e.clock}.
      </p>
    </div>`}async onSave(e){const t=new FormData(e.currentTarget);try{this.settings=await p.ahead.save({on:t.has("on"),from:Number(t.get("from")),to:Number(t.get("to"))})}catch(s){this.error=s instanceof v?s.message:String(s)}}};Se.styles=[A,S];N([c()],Se.prototype,"versions",2);N([c()],Se.prototype,"settings",2);N([c()],Se.prototype,"error",2);Se=N([y("psm-ahead-view")],Se);let U=class extends w{constructor(){super(...arguments),this.waits=!1,this.rest={},this.error="",this.diffs=new Map,this.open=new Set,this.shown="",this.polls=0}willUpdate(){const{one:e}=this;if(!e.compared||e.state==="comparing")return;this.polls+=1;const t=`${e.after} ${e.state}`;(t!==this.shown||e.state==="reading"&&this.polls%qs===0)&&(this.shown.startsWith(`${e.after} `)||(this.diffs=new Map),this.shown=t,this.load())}async load(){try{const e=await p.ahead.details(this.one.what);this.entries=e.entries,this.rest=e.rest}catch(e){this.error=e instanceof v?e.message:String(e)}}async go(e){this.error="";try{await p.ahead.go(this.one.what,e)}catch(t){this.error=t instanceof v?t.message:String(t)}this.dispatchEvent(new CustomEvent("went"))}render(){const{one:e}=this,t=e.state!==null,s=t&&e.installed===e.after;return r`<section class="card group">
      <header style="flex-wrap:wrap">
        <h2 class="grow">${e.name} ${t?e.after:e.installed}</h2>
        ${t?r`<span class="pill ${s?"ok":"warn"}">${s?"You have it":`You have ${e.installed??e.before}`}</span>`:r`<span class="pill ok">Nothing newer</span>`}
      </header>
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${t?r`
            ${this.renderState()}
            <p class="row" style="margin:0 0 10px; gap:4px 16px; font-size:13px">
              ${e.links?.map(i=>r`<a href=${i.url} target="_blank" rel="noopener noreferrer">${i.text}</a>`)}
            </p>
            ${e.compared&&this.entries?this.renderFound(this.entries):l}
          `:l}
      <psm-code></psm-code>
    </section>`}renderState(){const{one:e,settings:t}=this,s=(a,n)=>r`<button class="small" @click=${()=>{this.go(n)}}>${a}</button>`,i=e.why?r`<div class="banner warn">${e.why}. It is tried again in an hour.</div>`:l;if(e.state==="comparing")return r`<div class="banner ok" role="status">
        Getting the code of both versions and comparing it. That takes some minutes.
      </div>`;if(e.state==="reading"){const a=e.units?Math.round(e.done/e.units*100):0;return r`<div style="margin:4px 0 12px">
        <div
          class="bar" role="progressbar" aria-label="Reading what is different"
          aria-valuemin="0" aria-valuemax="100" aria-valuenow=${a}
        ><div style="width:${a}%"></div></div>
        <div class="row" style="margin-top:6px">
          <span class="hint grow" role="status">
            ${e.done} of ${e.units} parts read, the riskiest first.
            ${e.now?.length?r`Now: <span class="mono">${e.now.join(", ")}</span>`:l}
          </span>
          ${s("Pause","pause")}
        </div>
      </div>`}if(e.state==="paused")return r`${i}<div class="row" style="margin-bottom:10px">
        <span class="hint grow">Paused.</span>${s("Go on now","now")}${s("Go on at night","on")}
      </div>`;if(e.state==="open"){const a=t?.on&&t.ai,n=t&&t.from!==t.to?`between ${et(t.from)} and ${et(t.to)}`:"soon";return r`${i}<div class="row" style="margin-bottom:10px">
        <span class="hint grow">
          ${e.at_once?this.waits?"It begins when the other one is done.":"It begins in a moment.":a?`It ${e.compared?"goes on":"is looked through"} ${n}.`:"It has not been looked through."}
        </span>
        ${e.at_once?l:s(e.compared?"Go on now":"Look through it now","now")}
      </div>`}return l}renderFound(e){const t=a=>e.filter(a),s=this.one.state!=="done",i=t(a=>a.doubts.length>0).length;return r`
      <div class="row" style="margin-bottom:8px">
        <button class="small" @click=${()=>this.give(!1)}>Copy what stands out for an AI</button>
        <button class="small" @click=${()=>this.give(!0)}>The whole report</button>
      </div>
      ${i?r`<div class="banner bad">
            The AI has overlooked something that was put there as a test, next to ${i} of these. Do not rely
            on what it says there.
          </div>`:l}
      ${this.renderGroup("What you may have to do something about","An AI's guess. It can be wrong.",t(a=>a.todo))}
      ${this.renderGroup("New risks","Found by comparing the code, whatever an AI says about them.",t(a=>a.group==="risks"&&!a.todo))}
      ${this.renderGroup("What an AI has noticed","Guesses, the most serious first.",t(a=>a.group==="noted"&&!a.todo))}
      ${Object.entries(this.rest).map(([a,n])=>r`<details>
          <summary>${a}: ${n.length}</summary>
          <ul>
            ${n.map(o=>r`<li>${o}</li>`)}
          </ul>
        </details>`)}
      ${this.renderFolded(s?"Not read by an AI yet":"Not read by an AI",t(a=>a.group==="missed"&&!a.todo))}
      ${this.renderFolded("Nothing to report, says an AI",t(a=>a.group==="plain"&&!a.todo))}
    `}renderGroup(e,t,s){return s.length?r`<h4 style="margin-bottom:0">${e}: ${s.length}</h4>
      <p class="hint" style="margin:0 0 6px">${t}</p>
      ${s.map(i=>this.renderOne(i))}`:l}renderFolded(e,t){return t.length?r`<details
      ?open=${this.open.has(e)}
      @toggle=${s=>{const i=new Set(this.open);i[s.currentTarget.open?"add":"delete"](e),this.open=i}}
    >
      <summary>${e}: ${t.length}</summary>
      ${this.open.has(e)?t.map(s=>this.renderOne(s)):l}
    </details>`:l}renderOne(e){const t=this.diffs.get(e.name),[s,i]=e.lines,a=e.part==="function"?e.name.split(":")[1]:void 0;return r`<div class="perm">
      <div>
        ${e.findings.map(n=>this.renderSaid(n))}
        ${e.risks.length?r`<ul>
              ${e.risks.map(n=>r`<li>${n}</li>`)}
            </ul>`:l}
        ${e.summary?r`<p class="hint">An AI about it: ${e.summary}${e.unsure?` It could not tell: ${e.unsure}`:""}</p>`:l}
        ${e.missed&&e.missed!=="Nobody was asked"?r`<p class="hint">It said nothing about this: ${e.missed}</p>`:l}
        <p>
          ${a?r`<span class="mono">${a}</span>, `:l}<span class="mono hint">${e.file}:${s}</span>
          ${e.has_diff?r`<button class="link" aria-expanded=${t!==void 0} @click=${()=>{this.toggle(e)}}>
                ${t===void 0?"What has changed":"Hide it"}
              </button>`:r`<span class="hint">(${i-s+1} new lines)</span>`}
        </p>
        ${t===void 0?l:Ys(t)}
      </div>
      <div class="act">
        ${e.part==="function"?r`<span class="mark ${e.listed?"enforced":"none"}" title=${e.listed?"Somebody has been through this function as it is now, for this version of the app":"It has changed since somebody went through what extensions may use, or it is new"}>
              ${e.listed?"Reviewed for extensions":"Not reviewed for extensions"}
            </span>`:l}
      </div>
    </div>`}renderSaid(e){const[t,s]=Ot[e.severity]??Ot[3];return r`<div style="margin-bottom:6px">
      <h3>${e.message} <span class="pill ${t}">${s}</span></h3>
      <p>${e.data.details} ${e.data.sure==="yes"?l:r`<span class="hint">It is not sure.</span>`}</p>
    </div>`}async toggle(e){const t=new Map(this.diffs);if(t.has(e.name))t.delete(e.name);else try{t.set(e.name,(await p.ahead.difference(this.one.what,e.name)).diff)}catch(s){this.error=s instanceof v?s.message:String(s)}this.diffs=t}give(e){const{what:t,name:s,after:i}=this.one;this.dialog.give(`${s} ${i}: ${e?"the whole report":"what stands out"}`,`${t==="core"?"home-assistant":"home-assistant-os"}-${i}.md`,p.ahead.report(t,e))}};U.styles=[A,S,me,Gs,R`
      pre {
        margin: 8px 0 0;
        max-height: 420px;
        overflow: auto;
        font: 12px/1.55 ui-monospace, "Cascadia Code", Consolas, monospace;
        border: 1px solid var(--psm-line);
        border-radius: 8px;
        padding: 8px 0;
      }
      pre span {
        display: block;
        padding: 0 12px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      pre .more {
        background: color-mix(in srgb, var(--psm-ok) 14%, transparent);
      }
      pre .less {
        background: color-mix(in srgb, var(--psm-bad) 13%, transparent);
      }
      pre .at {
        color: var(--psm-muted);
      }
      summary {
        cursor: pointer;
        padding: 6px 0;
        font-size: 14px;
        font-weight: 600;
      }
      ul {
        margin: 2px 0 8px;
        padding-left: 20px;
        font-size: 13px;
        overflow-wrap: anywhere;
      }
      .perm ul {
        margin: 4px 0 0;
      }
      a {
        color: var(--psm-accent);
      }
    `];N([b({attribute:!1})],U.prototype,"one",2);N([b({attribute:!1})],U.prototype,"settings",2);N([b({type:Boolean})],U.prototype,"waits",2);N([c()],U.prototype,"entries",2);N([c()],U.prototype,"rest",2);N([c()],U.prototype,"error",2);N([c()],U.prototype,"diffs",2);N([c()],U.prototype,"open",2);N([ue("psm-code")],U.prototype,"dialog",2);U=N([y("psm-ahead-version")],U);function Ys(e){const t={"+":"more","-":"less","@":"at"};return r`<pre tabindex="0">${e.split(`
`).filter(s=>!/^(---|\+\+\+) (before|now)/.test(s)).map(s=>r`<span class=${t[s[0]??""]??""}>${s||" "}</span>`)}</pre>`}const tt={enforced:["Enforced","The sandbox holds it to this, whatever its code says"],tried:["Tried while running","It did this, and was refused"],guessed:["Guessed from the code","Read from its text without running it. It may be wrong, and something may be missing"],declared:["Declared by the add-on","The Supervisor holds an add-on to what it declares"],none:["Not enforced","Nothing holds it to this"]},_e=e=>r`<span class="mark ${e}" title=${tt[e][1]}>${tt[e][0]}</span>`,It={allowed:["ok","Allowed"],denied:["plain","Denied"],asking:["ask","Asking"],never:["plain","Never asked"]},Qt=e=>r`<span class="pill ${It[e.state][0]}">${It[e.state][1]}</span>`,Ks={area:"area ",label:"label ",type:"all of the kind ",integration:"all of "};function pt(e){const t=`${e.by?Ks[e.by]??"":""}${e.text}`;return e.never?`never ${t}`:e.write===void 0?t:`${t} (${e.write?"change":"read"})`}function Xt(e){if(e.state!=="allowed"||e.how==="none"||e.wide&&!e.kind)return l;const t=e.items.map(pt);if(e.wide){const i=e.scope,a=i?i.ha==="all"&&i.ext==="all"?": all entities":i.ha==="all"?": all of Home Assistant's":": all of other extensions'":"",n=e.items.some(o=>o.never)||i&&i.sens.length<5;return r`<span class="pill wild" title=${t.join(", ")}>
      Everything${a}${n?", with exceptions":""}
    </span>`}if(!t.length)return l;const s=t.slice(0,3).join(", ")+(t.length>3?` and ${t.length-3} more`:"");return r`<span class="pill list" title=${t.join(", ")}>List: ${s}</span>`}function st(e){if(!e)return"never so far";const t=(Date.now()/1e3-e)/60;return t<2?"just now":t<90?`${Math.round(t)} minutes ago`:t<2160?`${Math.round(t/60)} hours ago`:`${Math.round(t/1440)} days ago`}const Rt=(e,t)=>e.permissions.find(s=>s.id===t),Oe=e=>e.how==="enforced"?e.permissions.filter(t=>t.asking.length).length:0,Zs=(e,t,s)=>e===1?`1 ${t}`:`${e} ${s}`,es="Updates of your own extensions install with one click. Nothing about their code is asked, and they may do everything that Home Assistant can. The Python packages that they bring along are still looked at, for those are not yours.";function ts(e){if(e.category==="plugin")return"A card. It runs in the browser of whoever looks at it, and can do all that they can.";if(e.category==="theme")return"Colours and the like. It does nothing by itself.";if(e.own)return e.how==="enforced"?"Your own. It may do everything, in a process of its own.":"Your own. It runs inside Home Assistant and may do everything.";const t=e.permissions.filter(o=>o.state==="allowed");if(e.how==="declared")return t.length?"An add-on, held to the rights that it declares.":"An add-on without special rights.";if(e.how==="none")return"Runs inside Home Assistant and can do everything that Home Assistant can.";if(t.filter(o=>["configuration","commands","supervisor","core"].includes(o.id)).length)return"It has been allowed something that lets it do anything Home Assistant can.";const i=(o,d)=>{const h=Rt(e,o);return h.state!=="allowed"?`${d} only its own entities`:h.scope&&h.wide&&h.scope.ha!==h.scope.ext?`${d} all entities of ${h.scope.ha==="all"?"Home Assistant":"other extensions"}`:h.wide?`${d} ${h.items.some(u=>u.never)?"all entities but some":"all entities"}`:`${d} its own entities and those on a list`},a=Rt(e,"internet"),n=a.state!=="allowed"?"has no internet access":a.wide?"reaches the whole internet":`reaches ${Zs(a.items.length,"address","addresses")} on the internet`;return`It ${i("see","sees")}, ${i("control","controls")} and ${n}.`}const Ht={ha:"none",ext:"none",rules:[],sens:[]},Js={files:[],secrets:[],storage:[],integrations:[],calls:[],actions:[],starts:[],hears:[],topics:[],native:[],loads:[]};function te(e){const t=structuredClone(e??{});return{...t,permissions:t.permissions??[],devices:t.devices??[],network:{internet:t.network?.internet??"none",lan:t.network?.lan??"none",hosts:t.network?.hosts??[]},shares:{...structuredClone(Js),...t.shares},see:{...structuredClone(Ht),...t.see},control:{...structuredClone(Ht),...t.control}}}function Nt(e,[,t,s]){return t==="entity"?e.id===s:t==="area"?e.areas.includes(s):t==="label"?e.labels.includes(s):t==="type"?s===e.type||s===`${e.type}:${e.of}`:e.whose===s}function Qs(e,t){const s=e.ext?t.ext:t.ha;if(t.rules.some(a=>a[0]==="deny"&&Nt(e,a)))return!1;const i=t.rules.filter(a=>a[0]==="allow"&&Nt(e,a));return i.some(a=>a[1]==="entity"||a[1]==="integration")||i.length&&s!=="none"?!0:s==="all"&&(!e.sens||t.sens.includes(e.sens))}function Xs(e,t,s=[]){const i=new Map(e.entities.map(n=>[n.id,n])),a=(n,o=[])=>{const d=i.get(n);return!d||o.includes(n)?!d:d.whose&&s.includes(d.whose)?!0:Qs(d,t)&&d.members.every(h=>a(h,[...o,n]))};return new Set(e.entities.filter(n=>a(n.id)).map(n=>n.id))}const ei=e=>e.ha==="all"||e.ext==="all";function it(e){if(e.how==="guessed")return e.opens??e.name;const t=e.times&&e.times>1?`, ${e.times} times`:"";return`${e.opens??e.name}${t}`}const se=(e,t)=>e.find(s=>s.id===t),ss={secret:"secrets",storage:"storage",integration:"integrations",call:"calls",action:"actions",start:"starts",hear:"hears",topic:"topics",native:"native",load:"loads"};function at(e,t){const s=te(e),i=(a,n)=>a.includes(n)?a:[...a,n];for(const{allowed_by:a}of t){if(a.permission&&(s.permissions=i(s.permissions,String(a.permission))),a.device&&(s.devices=i(s.devices,String(a.device))),a.network&&(s.network[a.network]="all"),a.host){s.network.hosts=i(s.network.hosts,String(a.host));const n=/^(10|127|169\.254|172\.(1[6-9]|2\d|3[01])|192\.168)\.|^f[cde]|\.(local|lan|home|internal)$/i.test(String(a.host))?"lan":"internet";s.network[n]==="none"&&(s.network[n]="listed")}if(a.file){const n=String(a.file),o=!!a.write||s.shares.files.some(d=>d.path===n&&d.write);s.shares.files=[...s.shares.files.filter(d=>d.path!==n),{path:n,write:o}]}for(const n of["see","control"]){if(!a[n])continue;const[o,...d]=String(a[n]).split(":"),h=d.length?["allow",o,d.join(":")]:["allow","entity",o];s[n].rules.some(u=>u[1]===h[1]&&u[2]===h[2])||s[n].rules.push(h),d.length&&s[n].ha==="none"&&(s[n].ha="list")}for(const[n,o]of Object.entries(ss))a[n]&&a[n]!=="*"&&(s.shares[o]=i(s.shares[o],String(a[n])))}return s}var ti=Object.defineProperty,Ye=(e,t,s,i)=>{for(var a=void 0,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=o(t,s,a)||a);return a&&ti(t,s,a),a};function je(e){return e instanceof v?`${e.message}${e.detail?` (${e.detail})`:""}`:String(e)}function ut(e,t){return t.reloaded?`Installed ${e.slug} and loaded it, no restart needed${t.reload_note?`. ${t.reload_note}`:""}`:t.unchanged?`Installed ${e.slug}. Nothing that runs here has changed, so it needs no restart.`:e.category!=="integration"?`Installed ${e.slug}`:`Installed ${e.slug}. ${t.reload_note??"Restart Home Assistant to load it."}`}const is="The newer version is the same in everything that is installed here. What has changed is in other parts of the repository.";function K(e){if(!e)return"unknown";const t=new Date(e);return Number.isNaN(t.getTime())?e:t.toLocaleString(void 0,{dateStyle:"medium",timeStyle:"short"})}function as(e){return e.last_checked?`checked ${st(new Date(`${e.last_checked.replace(" ","T")}Z`).getTime()/1e3)}`:"never checked"}function Ie(e){const t=e.of?Math.round(100*e.done/e.of):0;return r`<div role="progressbar" aria-valuenow=${t} aria-valuemin="0" aria-valuemax="100" aria-label="Reading its code">
    <div style="height:4px; border-radius:2px; overflow:hidden; background:color-mix(in srgb, var(--psm-accent) 18%, transparent)">
      <div style="height:100%; width:${Math.max(t,4)}%; background:var(--psm-accent); transition:width 0.3s"></div>
    </div>
    <p class="hint" style="margin:6px 0 0">
      ${e.doing}${e.of?e.what==="code"?`. ${t} % is done`:`. ${e.done} of ${e.of} packages are done`:""}
    </p>
  </div>`}class ae extends w{constructor(){super(...arguments),this.busy="",this.error="",this.notice=""}static{this.styles=[A,S,me]}connectedCallback(){super.connectedCallback(),this.begin()}async begin(){try{await this.load()}catch(t){this.error=je(t)}}go(t,s=!1){this.dispatchEvent(new CustomEvent("go",{detail:{...t,replace:s},bubbles:!0,composed:!0}))}async act(t,s,i){this.busy=t,this.error=this.notice="";try{const a=await s();return this.notice=typeof i=="function"?i(a):i,await this.load(),a}catch(a){const n=je(a);await this.load().catch(()=>{}),this.error=n;return}finally{this.busy=""}}async updateNow(t){const s=t.available_ref??void 0;this.reading=void 0,await this.act(t.id,async()=>{try{return await p.repos.prepare(t.id,s,i=>this.reading=i),this.reading={doing:"Installing it",done:0,of:0,what:"packages"},await p.repos.install(t.id,s,void 0,!0)}catch(i){if(!(i instanceof v)||i.code!=="AsksForMore")throw i;this.go({page:"review",id:t.id,ref:s,notice:i.message});return}},i=>i?ut(t,i):""),this.reading=void 0}renderSaid(){return r`
      ${this.error?r`<div class="banner bad" role="alert">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok" role="status">${this.notice}</div>`:l}
    `}}Ye([c()],ae.prototype,"busy");Ye([c()],ae.prototype,"error");Ye([c()],ae.prototype,"notice");Ye([c()],ae.prototype,"reading");var si=Object.defineProperty,ii=Object.getOwnPropertyDescriptor,P=(e,t,s,i)=>{for(var a=i>1?void 0:i?ii(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&si(t,s,a),a};const Dt=e=>e?K(`${e.replace(" ","T")}Z`):"never";let k=class extends w{constructor(){super(...arguments),this.items=[],this.busy=!1,this.error="",this.notice="",this.adding=!1,this.kind="ssh",this.importing=!1,this.copied="",this.code="",this.search="",this.only="all",this.open="",this.fresh="",this.asking=""}connectedCallback(){super.connectedCallback(),this.load()}async load(){try{this.items=await p.credentials.list()}catch(e){this.error=e instanceof v?e.message:String(e)}}render(){const e=this.items.filter(i=>this.trouble(i)).length,t=this.items.filter(i=>!i.repos.length).length,s=[`${this.items.length} here`,e?`${e} with a problem`:"",t?`${t} not used`:""];return r`
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?r`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Credentials</h2>
            <p class="hint" style="margin:0">
              ${this.items.length?s.filter(Boolean).join(", "):"One for each private repository, so that one that leaks opens nothing else."}
            </p>
          </div>
          ${this.items.some(i=>i.repos.length)?r`<button ?disabled=${this.busy} @click=${()=>this.check(this.items)}>Check all</button>`:l}
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add credential"}
          </button>
        </div>
      </div>

      ${this.renderRecovery()} ${this.adding?this.renderForm():l}
      ${this.items.length?this.renderList(e,t):l}
    `}trouble(e){return e.lost?"Cannot be read":e.repos.some(t=>t.last_error)?"Last fetch failed":""}locked(e){return e.tier==="protected"&&!this.status.unlocked}name(e){return e.repos.length===1?e.repos[0].name:e.label}found(e){const t=[e.label,e.kind,e.tier,e.username,e.fingerprint,e.public_key,...e.repos.map(s=>`${s.host}/${s.owner}/${s.name}`)].join(`
`).toLowerCase();return this.search.toLowerCase().split(/\s+/).every(s=>t.includes(s))}renderList(e,t){const s=this.items.filter(a=>this.only==="all"||(this.only==="trouble"?this.trouble(a):!a.repos.length)).filter(a=>this.found(a)).sort((a,n)=>+!!this.trouble(n)-+!!this.trouble(a)||this.name(a).localeCompare(this.name(n),void 0,{sensitivity:"base"})),i=(a,n)=>r`<button
      class=${this.only===a?"primary":""}
      aria-pressed=${this.only===a}
      @click=${()=>this.only=a}
    >
      ${n}
    </button>`;return r`<div class="card list">
      ${this.items.length>3||this.search?r`<div class="tools row">
            <input
              type="search"
              placeholder="Name, repository, key or fingerprint"
              aria-label="Search credentials"
              .value=${this.search}
              @input=${a=>this.search=a.target.value.trim()}
            />
            ${e||t?r`${i("all","All")}
                ${e?i("trouble",`With a problem (${e})`):l}
                ${t?i("unused",`Not used (${t})`):l}`:l}
          </div>`:l}
      ${s.length?s.map(a=>this.renderCredential(a)):r`<div class="empty">Nothing like that.</div>`}
    </div>`}renderCredential(e){const t=this.open===e.id,s=this.trouble(e),i=this.name(e),a=[e.repos.length===1?`${e.repos[0].owner} on ${e.repos[0].host}`:"",e.repos.length>1?`${e.repos.length} repositories`:"",e.label.includes(i)?"":e.label];return r`<div class="one ${t?"open":""}">
      <button class="head" aria-expanded=${t} @click=${()=>this.toggle(e)}>
        <span class="arrow" aria-hidden="true">›</span>
        <span class="grow">
          <b>${i}</b>
          <span class="hint">${a.filter(Boolean).join(", ")}</span>
        </span>
        ${s?r`<span class="pill bad">${s}</span>`:l}
        ${this.locked(e)?r`<span class="pill warn">Locked</span>`:l}
        ${e.repos.length?l:r`<span class="pill plain">Not used</span>`}
        ${e.tier==="protected"?r`<span class="pill plain">Protected</span>`:l}
        ${e.kind==="token"?r`<span class="pill plain">Token</span>`:l}
      </button>
      ${t?this.renderMore(e):l}
    </div>`}toggle(e){this.open=this.open===e.id?"":e.id,this.asking=""}renderMore(e){const t=this.locked(e);return r`<div class="more">
      ${e.lost?this.renderLost(e):l} ${this.fresh===e.id?this.renderFresh(e):l}
      ${e.public_key?r`<label style="margin:0">
            <span>Public key</span>
            <span class="key">
              <input readonly .value=${e.public_key} @focus=${s=>s.target.select()} />
              <button @click=${()=>this.copyText(e.id,e.public_key??"")}>
                ${this.copied===e.id?"Copied":"Copy"}
              </button>
            </span>
          </label>`:l}
      <dl>
        ${e.repos.map(s=>r`<dt>Used by</dt>
            <dd>
              <button class="link" @click=${()=>this.go({page:"extension",id:s.id})}>${s.owner}/${s.name}</button>
              <span class="hint">, last fetched ${Dt(s.last_checked)}</span>
              ${s.keys_url&&e.kind==="ssh"?r`<span class="hint">, </span><a href=${s.keys_url} target="_blank" rel="noreferrer">its deploy keys</a>`:l}
              ${s.last_error?r`<div style="color:var(--psm-bad)">${s.last_error}</div>`:l}
            </dd>`)}
        ${e.fingerprint?r`<dt>Fingerprint</dt><dd class="mono">${e.fingerprint}</dd>`:l}
        ${e.username?r`<dt>Username</dt><dd>${e.username}</dd>`:l}
        <dt>Label</dt><dd>${e.label}</dd>
        <dt>Encrypted with</dt>
        <dd>${e.tier==="protected"?"your passphrase":"the key file, so that updates need nobody"}</dd>
        <dt>Made</dt><dd>${Dt(e.created_at)}</dd>
      </dl>
      ${this.asking?this.renderAsking(e):r`<div class="actions">
        ${e.repos.length?r`<button ?disabled=${this.busy||t} @click=${()=>this.check([e])}>Check</button>`:l}
        ${e.kind==="ssh"?r`<button ?disabled=${this.busy||t} @click=${()=>this.asking="rotate"}>Rotate key</button>`:l}
        <button ?disabled=${this.busy} @click=${()=>this.asking="rename"}>Rename</button>
        <button
          ?disabled=${this.busy||e.lost||!this.status.passphrase_set||!this.status.unlocked}
          title=${this.status.passphrase_set?"":"Set a passphrase on the Vault tab first"}
          @click=${()=>this.move(e)}
        >
          Move to ${e.tier==="protected"?"unattended":"protected"}
        </button>
        <button
          class="danger"
          ?disabled=${this.busy||e.repos.length>0}
          title=${e.repos.length?"A repository uses it":""}
          @click=${()=>this.asking="delete"}
        >
          Delete
        </button>
      </div>`}
    </div>`}renderLost(e){return r`<p>
      ${this.status.recovery_made_at?"Enter your recovery code above. If you have none: ":""}
      ${e.kind==="ssh"?"Rotate the key, and put the new one in place of the old one in the deploy keys of the repository.":"Add the token once more, choose it for the repositories that use this one, and delete this one."}
    </p>`}renderFresh(e){const t=e.repos[0];return r`<div class="fresh">
      <b>This key is new</b>, and the git host does not know it yet.
      <ol>
        <li>Copy the public key.</li>
        <li>
          Add it to
          ${t?.keys_url?r`<a href=${t.keys_url} target="_blank" rel="noreferrer">the deploy keys of ${t.name}</a>`:"the deploy keys of its repository"}. It needs no write access.
        </li>
        <li>${t?"Check it here. Then remove the old one there.":"Add the extension, and choose this credential."}</li>
      </ol>
    </div>`}renderAsking(e){if(this.asking==="rename")return r`<form class="key" style="margin-top:12px" @submit=${s=>this.rename(s,e)}>
        <input name="label" required maxlength="120" aria-label="Label" .value=${e.label} />
        <button type="button" @click=${()=>this.asking=""}>Cancel</button>
        <button class="primary" type="submit" ?disabled=${this.busy}>Rename</button>
      </form>`;const t=this.asking==="rotate";return r`<div class="question" style="margin-top:12px; border:0">
      <div>
        ${t?e.lost?"Make a new key in place of the one that cannot be read?":"Make a new key? The present one is gone at once, and nothing can be fetched until the git host has the new one.":`Delete ${e.label}? Nobody can bring it back.`}
      </div>
      <div class="row">
        <button @click=${()=>this.asking=""}>Cancel</button>
        <button
          class=${t?"primary":"danger"}
          ?disabled=${this.busy}
          @click=${()=>t?this.rotate(e):this.deleteCredential(e)}
        >
          ${t?"Make a new key":"Delete"}
        </button>
      </div>
    </div>`}renderRecovery(){const{recovery_made_at:e,lost:t}=this.status,s=this.items.filter(i=>i.tier==="unattended").length;return this.code?r`<div class="card">
        <h3>Your recovery code</h3>
        <p>
          Keep it where you keep your passwords, and not only on this device. It is not shown again,
          and one that was made before does not work any more.
        </p>
        <p class="mono" style="font-size:1.1em;user-select:all">${this.code}</p>
        <div class="actions">
          <button @click=${()=>this.copyText("code",this.code)}>${this.copied==="code"?"Copied":"Copy"}</button>
          <button class="primary" @click=${()=>this.code=""}>I have saved it</button>
        </div>
      </div>`:t?r`<div class="card">
        <h3>${t} ${t===1?"credential cannot":"credentials cannot"} be read</h3>
        <p>
          This add-on was restored from a backup, and what it encrypts with is no part of one.
          ${e?`Enter the recovery code that was made on ${e}.`:"There is no recovery code, so each of them has to be renewed below."}
        </p>
        ${e?r`<form @submit=${this.onRecover}>
              <label><span>Recovery code</span><input name="code" required autocomplete="off" spellcheck="false" class="mono" /></label>
              <div class="actions"><button class="primary" type="submit" ?disabled=${this.busy}>Recover</button></div>
            </form>`:l}
      </div>`:s?r`<div class="card">
      <div class="row">
        <div class="grow">
          <h3>Recovery code</h3>
          <p class="hint" style="margin:0">
            ${e?`Made on ${e}. After a backup is restored, your credentials can be read again with it.`:"A backup does not contain what your credentials are encrypted with. With a recovery code they can be read again after one is restored. Without it, each of them has to be renewed."}
          </p>
        </div>
        ${e?l:r`<span class="pill warn">none yet</span>`}
        <button class=${e?"":"primary"} ?disabled=${this.busy} @click=${this.makeCode}>
          ${e?"Make a new one":"Make a recovery code"}
        </button>
      </div>
    </div>`:l}makeCode(){this.act(async()=>{this.code=(await p.vault.recoveryCode()).code},"")}onRecover(e){e.preventDefault();const t=String(new FormData(e.target).get("code")??"");this.act(()=>p.vault.recover(t),"Your credentials can be read again")}renderForm(){return r`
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
    `}go(e){this.dispatchEvent(new CustomEvent("go",{detail:e,bubbles:!0,composed:!0}))}async copyText(e,t){try{await navigator.clipboard.writeText(t),this.copied=e,setTimeout(()=>this.copied="",2e3)}catch{this.error="Clipboard access was refused, select the text manually"}}async act(e,t){this.busy=!0,this.error="",this.notice="",this.asking="";try{await e(),this.notice=t}catch(s){this.error=s instanceof v?s.message:String(s)}finally{await this.load(),this.busy=!1,this.dispatchEvent(new CustomEvent("credentials-changed",{bubbles:!0,composed:!0}))}}check(e){const t=e.filter(i=>!this.locked(i)&&!i.lost),s=t.flatMap(i=>i.repos);this.act(async()=>{const a=(await Promise.allSettled(s.map(n=>p.repos.refresh(n.id)))).filter(n=>n.status==="rejected").length;if(a)throw new Error(`${a} of ${s.length} could not be fetched`);t.some(n=>n.id===this.fresh)&&(this.fresh="")},s.length===1?`${s[0].name} can be fetched`:`All ${s.length} can be fetched`)}onCreate(e){e.preventDefault();const t=new FormData(e.target),s={kind:this.kind,label:String(t.get("label")??""),tier:String(t.get("tier")??"unattended")};if(this.kind==="ssh"&&this.importing&&(s.private_key=String(t.get("private_key")??"")),this.kind==="token"){s.token=String(t.get("token")??"");const i=String(t.get("username")??"").trim();i&&(s.username=i)}this.act(async()=>{const i=await p.credentials.create(s);this.adding=!1,this.search="",this.only="all",this.open=i.id,i.kind==="ssh"&&!s.private_key&&(this.fresh=i.id)},"Credential created")}rotate(e){this.act(async()=>{await p.credentials.rotate(e.id),this.fresh=e.id},"")}rename(e,t){e.preventDefault();const s=String(new FormData(e.target).get("label")??"").trim();this.act(()=>p.credentials.rename(t.id,s),"Renamed")}move(e){const t=e.tier==="protected"?"unattended":"protected";this.act(()=>p.credentials.setTier(e.id,t),`Moved to the ${t} tier`)}deleteCredential(e){this.act(()=>p.credentials.remove(e.id),"Credential deleted")}};k.styles=[A,S,R`
      .list {
        padding: 0;
        overflow: hidden;
      }
      .tools {
        padding: 12px 20px;
        border-bottom: 1px solid var(--psm-line);
      }
      .tools input {
        max-width: 340px;
      }
      .one {
        border-bottom: 1px solid var(--psm-line);
      }
      .one:last-child {
        border-bottom: 0;
      }
      button.head {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 12px;
        align-items: center;
        width: 100%;
        padding: 10px 20px;
        border: 0;
        border-radius: 0;
        text-align: left;
        font-size: 14px;
      }
      button.head:hover,
      .one.open > button.head {
        background: color-mix(in srgb, var(--psm-accent) 6%, transparent);
      }
      .arrow {
        color: var(--psm-muted);
        transition: transform 120ms ease;
      }
      .open .arrow {
        transform: rotate(90deg);
      }
      .more {
        padding: 4px 20px 16px 20px;
      }
      .key {
        display: flex;
        gap: 8px;
        align-items: center;
      }
      .key input {
        font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
        font-size: 12px;
      }
      .key button {
        white-space: nowrap;
      }
      .fresh {
        margin: 6px 0 14px;
        padding: 10px 14px;
        border-left: 3px solid var(--psm-warn);
        background: color-mix(in srgb, var(--psm-warn) 10%, transparent);
        font-size: 13px;
      }
      ol {
        margin: 6px 0 0;
        padding-left: 20px;
      }
      a {
        color: var(--psm-accent);
      }
      dl {
        margin: 12px 0 0;
      }
    `];P([b({attribute:!1})],k.prototype,"status",2);P([c()],k.prototype,"items",2);P([c()],k.prototype,"busy",2);P([c()],k.prototype,"error",2);P([c()],k.prototype,"notice",2);P([c()],k.prototype,"adding",2);P([c()],k.prototype,"kind",2);P([c()],k.prototype,"importing",2);P([c()],k.prototype,"copied",2);P([c()],k.prototype,"code",2);P([c()],k.prototype,"search",2);P([c()],k.prototype,"only",2);P([c()],k.prototype,"open",2);P([c()],k.prototype,"fresh",2);P([c()],k.prototype,"asking",2);k=P([y("psm-credentials-view")],k);const re=Kt(class extends Zt{constructor(e){if(super(e),e.type!==ye.PROPERTY&&e.type!==ye.ATTRIBUTE&&e.type!==ye.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!Ds(e))throw Error("`live` bindings can only contain a single expression")}render(e){return e}update(e,[t]){if(t===J||t===l)return t;const s=e.element,i=e.name;if(e.type===ye.PROPERTY){if(t===s[i])return J}else if(e.type===ye.BOOLEAN_ATTRIBUTE){if(!!t===s.hasAttribute(i))return J}else if(e.type===ye.ATTRIBUTE&&s.getAttribute(i)===t+"")return J;return Jt(e),t}});var ai=Object.defineProperty,ni=Object.getOwnPropertyDescriptor,ne=(e,t,s,i)=>{for(var a=i>1?void 0:i?ni(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&ai(t,s,a),a};const ri=[["none","None"],["list","Chosen"],["all","Everything"]],oi=[["entity","entity"],["area","area"],["label","label"],["type","kind"]],Mt={scripts:[["starts","Only these scripts, scenes, automations and events","script.good_night or event:doorbell"]],secrets:[["secrets","Secrets, by their names in secrets.yaml","wifi_password"],["storage","What others have stored, by its name in .storage","core.area_registry"]],others:[["integrations","All of these extensions and integrations","mqtt"]],unreviewed:[["actions","Actions","camera.snapshot"],["calls","Functions","homeassistant.core:StateMachine.something_new"]],mqtt:[["topics","Only these topics, with + and # as MQTT has them","beeper/#"]],native:[["native","Packages, or “its own files” for those of the extension, or “in memory”","numpy"]],loads:[["loads","What stored data may call, by its place in Python","statistics.NormalDist"]]},Qe={scripts:"All scripts, scenes and automations, also those that you add later",secrets:"All of them, also those that you add later",mqtt:"All topics",internet:"The whole internet",lan:"All of your home network"},li=/\.(bin|bmp|csv|db|flac|gif|gz|ico|jpe?g|log|mkv|mp[34]|ogg|pdf|pem|png|sqlite|tsv|txt|wav|webp|zip)$/i;let B=class extends w{constructor(){super(...arguments),this.who="",this.draft=te(null),this.by="area",this.search="",this.sure=!1,this.wrong="",this.own=[]}open(e){return this.info=e.info,this.who=e.who,this.own=e.own,this.options=e.options,this.choices=e.choices,this.draft=te(e.access),this.search=this.wrong="",this.sure=!1,this.dialog.showModal(),new Promise(t=>this.answer=t)}finish(e){this.dialog.close(),this.answer?.(e),this.answer=void 0}get strong(){return this.info?.group==="all"}render(){const e=this.info;return r`<dialog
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
                      .checked=${re(this.sure)}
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
          ${Object.entries(this.options.devices).map(([t,s])=>this.check(s,this.draft.devices.includes(t),i=>{this.draft.devices=We(this.draft.devices,t,i)}))}
        </div>`;case"names":case"topics":return this.renderLists(e.id);default:return l}}check(e,t,s){return r`<label>
      <input
        type="checkbox"
        .checked=${re(t)}
        @change=${i=>{s(i.target.checked),this.requestUpdate()}}
      />
      <span>${e}</span>
    </label>`}renderLists(e){const t=this.draft.permissions.includes(e),s=Mt[e].map(([i,a,n])=>this.renderList(a,this.draft.shares[i],n,this.known(i),o=>{this.draft.shares={...this.draft.shares,[i]:o}}));return Qe[e]?r`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${re(!t)} @change=${()=>this.setAll(e,!1)} />
        Only what is listed
      </label>
      ${t?l:s}
      <label class="inline">
        <input type="radio" name="all" .checked=${re(t)} @change=${()=>this.setAll(e,!0)} />
        ${Qe[e]}
      </label>
    </fieldset>`:s}setAll(e,t){this.draft.permissions=We(this.draft.permissions,e,t),this.requestUpdate()}known(e){if(e==="starts")return(this.choices?.entities??[]).filter(t=>["script","scene","automation"].includes(t.type)).map(t=>t.id);if(e==="integrations"){const t=this.choices?.extensions.map(s=>s.id)??[];return[...new Set([...t,...this.options.names.integrations??[]])]}return this.options.names[e]??[]}renderList(e,t,s,i,a){const n=`known-${e.length}-${s.length}`,o=d=>{d.preventDefault();const h=d.currentTarget.elements.namedItem("name"),u=h.value.split(",").map(f=>f.trim()).filter(Boolean);a([...new Set([...t,...u])]),h.value="",this.requestUpdate()};return r`<div style="margin:12px 0">
      <h3 style="font-size:13px; margin-bottom:6px">${e}</h3>
      <div class="chips">
        ${t.map(d=>r`<span class="chip">${d}
            <button class="cross" aria-label="Remove ${d}" @click=${()=>{a(t.filter(h=>h!==d)),this.requestUpdate()}}>×</button></span>`)}
      </div>
      <form class="row" @submit=${o}>
        <input class="grow" name="name" list=${n} autocomplete="off" aria-label="Add to: ${e}" placeholder="for example ${s}" />
        <datalist id=${n}>${i.filter(d=>!t.includes(d)).map(d=>r`<option value=${d}></option>`)}</datalist>
        <button type="submit">Add</button>
      </form>
    </div>`}renderHosts(e){const t=this.draft.network,s=t[e],i=a=>{this.draft.network={...t,[e]:a},this.requestUpdate()};return r`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${re(s!=="all")} @change=${()=>i("listed")} />
        Only these addresses
      </label>
      ${s==="all"?l:this.renderList("Names and addresses. This list is for the internet and for your home network",t.hosts,e==="internet"?"api.vendor.test or *.vendor.test":"192.0.2.10 or nas.local",[],a=>{this.draft.network={...this.draft.network,hosts:a,[e]:"listed"}})}
      <label class="inline">
        <input type="radio" name="all" .checked=${re(s==="all")} @change=${()=>i("all")} />
        ${Qe[e]}
      </label>
    </fieldset>`}renderFiles(){const e=this.draft.shares.files,t=i=>{this.draft.shares={...this.draft.shares,files:i},this.requestUpdate()},s=i=>{i.preventDefault();const a=i.currentTarget,n=new FormData(a),o=String(n.get("path")??"").trim();o&&(t([...e.filter(d=>d.path!==o),{path:o,write:n.get("write")==="on"}]),a.reset())};return r`
      <p class="hint" style="margin:12px 0 6px">
        It has a folder of its own for its files, always. This is about yours: from the folder of the
        configuration, such as <code>letters</code>, or whole, such as <code>/media/clips</code>.
      </p>
      ${e.map(i=>r`<div class="row part" style="padding:8px 0">
          <code class="grow">${i.path}</code>
          <select
            style="width:auto"
            aria-label="What it may do with ${i.path}"
            @change=${a=>t(e.map(n=>n===i?{...i,write:a.target.value==="w"}:n))}
          >
            <option value="r" ?selected=${!i.write}>read</option>
            <option value="w" ?selected=${i.write}>read and change</option>
          </select>
          <button class="small" @click=${()=>t(e.filter(a=>a!==i))}>Remove</button>
          ${i.write&&!i.path.startsWith("/media")&&!i.path.startsWith("/share")&&!li.test(i.path)?r`<div class="note" style="flex:1 0 100%; margin:0">
                Home Assistant or an add-on may do what is in there. Whoever can change it
                <b>can do anything that Home Assistant can</b>.
              </div>`:l}
        </div>`)}
      <form class="row part" @submit=${s}>
        <input class="grow" name="path" aria-label="Path" placeholder="letters or /media/clips" autocomplete="off" />
        <label class="inline" style="margin:0"><input type="checkbox" name="write" /> to change as well</label>
        <button type="submit">Add</button>
      </form>
    `}renderScope(e){const t=this.draft[e],s=this.choices;if(!s)return r`<div class="banner warn">Home Assistant did not say which entities there are.</div>`;const i=ei(t),a=Xs(s,t,this.own),n=s.entities.filter(u=>!u.whose||!this.own.includes(u.whose)),o=n.filter(u=>a.has(u.id)).length,d=this.search.toLowerCase(),h=n.filter(u=>!d||`${u.id} ${u.name??""}`.toLowerCase().includes(d)).sort((u,f)=>Number(a.has(f.id))-Number(a.has(u.id))).slice(0,200);return r`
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
      ${i?r`<div class="part">
            “Everything” includes entities that you add later. These kinds stay out unless you tick
            them:
            <div class="checks">
              ${Object.entries(this.options.kinds).map(([u,f])=>this.check(f,t.sens.includes(u),g=>this.setScope(e,{sens:We(t.sens,u,g)})))}
            </div>
          </div>`:l}
      <div class="part">
        <b>${i?"Exceptions and additions":"By area, label, kind or entity"}</b>
        <div class="chips" style="margin:8px 0">
          ${t.rules.filter(u=>u[1]!=="integration").map(u=>r`<span class="chip" style=${u[0]==="deny"?"border-color:var(--psm-bad)":""}>
                ${u[0]==="deny"?"never ":""}${u[1]==="entity"?"":`${u[1]==="type"?"kind":u[1]} `}${this.nameOf(u)}
                <button class="cross" aria-label="Remove" @click=${()=>this.setScope(e,{rules:t.rules.filter(f=>f!==u)})}>×</button>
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
          <b class="grow">That comes to ${o} of ${n.length} entities, besides its own</b>
          <input
            type="search"
            style="width:200px"
            placeholder="Search"
            aria-label="Search entities"
            .value=${this.search}
            @input=${u=>this.search=u.target.value}
          />
        </div>
        <div class="ents" tabindex="0">
          ${h.map(u=>r`<div class=${a.has(u.id)?"":"off"}>
              <span class="pill ${a.has(u.id)?"ok":"plain"}">
                ${a.has(u.id)?e==="see"?"sees":"controls":e==="see"?"hidden":"no"}
              </span>
              <code class="grow">${u.id}</code>
              <span class="hint">${u.name??""}</span>
            </div>`)}
        </div>
      </div>
    `}setScope(e,t){this.draft={...this.draft,[e]:{...this.draft[e],...t}}}sides(e,t){const s=this.draft[e][t];return r`<span class="seg" role="group" aria-label=${t==="ha"?"Home Assistant's":"Other extensions'"}>
      ${ri.map(([i,a])=>r`<button
          aria-pressed=${s===i?"true":"false"}
          @click=${()=>{const n=this.draft[e],o=t==="ext"&&i==="none";this.setScope(e,{[t]:i,rules:o?n.rules.filter(d=>d[1]!=="integration"||d[0]==="deny"):n.rules})}}
        >${a}</button>`)}
    </span>`}renderExtensions(e,t,s){const i=n=>s.entities.filter(o=>o.whose===n).length,a=s.extensions.filter(n=>!this.own.includes(n.id)&&n.id!=="psm_reloader");return a.length?r`<div class="checks" style="margin-top:8px">
      ${a.map(n=>{const o=t.rules.some(h=>h[0]==="allow"&&h[1]==="integration"&&h[2]===n.id),d=i(n.id);return this.check(r`${n.name} <span class="hint">${d} ${d===1?"entity":"entities"}</span>`,o,h=>{const u=t.rules.filter(f=>!(f[1]==="integration"&&f[2]===n.id));this.setScope(e,{rules:h?[...u,["allow","integration",n.id]]:u})})})}
    </div>`:r`<p class="hint" style="margin:8px 0 0">There are no others.</p>`}nameOf([,e,t]){return(e==="area"?this.choices?.areas:e==="label"?this.choices?.labels:void 0)?.find(i=>i.id===t)?.name??t}renderAddRule(e,t,s){const i=this.by==="area"?s.areas:this.by==="label"?s.labels:[...new Set(s.entities.map(n=>this.by==="entity"?n.id:n.type))].sort().map(n=>({id:n,name:n})),a=n=>{const o=this.renderRoot.querySelector("#value"),d=o.value.trim(),h=i.find(g=>g.id===d||g.name===d)?.id;if(!h){this.wrong=d?`There is no ${d}`:"Choose one first";return}this.wrong="";const u=t.rules.filter(g=>!(g[1]===this.by&&g[2]===h)),f=n==="allow"&&this.by!=="entity"&&t.ha==="none"&&t.ext==="none";this.setScope(e,{rules:[...u,[n,this.by,h]],...f?{ha:"list"}:{}}),o.value=""};return r`<div class="row">
      <select style="width:auto" aria-label="By" @change=${n=>this.by=n.target.value}>
        ${oi.map(([n,o])=>r`<option value=${n} ?selected=${n===this.by}>${o}</option>`)}
      </select>
      <input id="value" class="grow" list="values" autocomplete="off" aria-label="Which" placeholder="Choose or type" />
      <datalist id="values">${i.map(n=>r`<option value=${n.name}></option>`)}</datalist>
      <button @click=${()=>a("allow")}>Allow</button>
      <button @click=${()=>a("deny")}>Never</button>
    </div>`}save(e){const t=this.info.id,s=this.draft;if(e)this.info.kind||(s.permissions=We(s.permissions,t,!0));else{s.permissions=s.permissions.filter(i=>i!==t),(t==="see"||t==="control")&&(s[t]={ha:"none",ext:"none",rules:[],sens:[]}),t==="see"&&(s.shares.hears=[]),(t==="internet"||t==="lan")&&(s.network[t]="none"),t==="devices"&&(s.devices=[]),t==="files"&&(s.shares.files=[]);for(const[i]of Mt[t]??[])s.shares[i]=[]}this.finish(s)}};B.styles=[A,S,me,R`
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
    `];ne([c()],B.prototype,"info",2);ne([c()],B.prototype,"who",2);ne([c()],B.prototype,"draft",2);ne([c()],B.prototype,"by",2);ne([c()],B.prototype,"search",2);ne([c()],B.prototype,"sure",2);ne([c()],B.prototype,"wrong",2);ne([ue("dialog")],B.prototype,"dialog",2);B=ne([y("psm-access-dialog")],B);function We(e,t,s){const i=e.filter(a=>a!==t);return s?[...i,t]:i}var di=Object.defineProperty,hi=Object.getOwnPropertyDescriptor,F=(e,t,s,i)=>{for(var a=i>1?void 0:i?hi(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&di(t,s,a),a};const ci=1500,pi={1:["bad","Serious, it says"],2:["warn","Look at this"],3:["plain","Worth knowing"],4:["plain","Worth knowing"]},ui={yes:"",partly:"It is not quite sure.",no:"It says that this is a guess."},mi={"talks-to-ai":"has text in it that is meant for an AI","hidden-text":"has text in it that cannot be seen",probe:"made the AI overlook something that was put there as a test"},Re=e=>({file:e.data.file,line:e.range.start.line+1,column:e.range.start.character?e.range.start.character+1:null,why:e.message,package:e.data.package}),gi={"sends-out":["internet"],network:["lan"],controls:["control"],credentials:["files","secrets"],"runs-code":["commands"]};function ns(e,t,s,i){const a=o=>s.some(d=>{const h=Re(o);return d.file===h.file&&(d.package??null)===h.package&&d.line!==null&&d.line>=h.line-1&&d.line<=Math.max(o.range.end.line,h.line)+1}),n=e.filter(o=>o.severity<3&&(gi[o.code]?.includes(t)||a(o))).slice(0,3);return n.length?r`<div class="want">
    <span class="mark guessed">An AI's guess</span>
    ${n.map(o=>r`<div style="margin-top:4px" title=${o.data.details??""}>
        ${o.message}
        <button class="link mono" @click=${()=>i(Re(o))}>${xe(Re(o))}</button>
      </div>`)}
  </div>`:l}let he=class extends w{constructor(){super(...arguments),this.rid="",this.ref="",this.error=""}connectedCallback(){super.connectedCallback(),this.load(!0)}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this.timer)}get state_(){return this.about?.progress?.state}async load(e=!1){window.clearTimeout(this.timer);try{if(this.settings??=await p.ai.settings(),!this.settings.url)return;this.about=await p.repos.ai(this.rid,this.ref),this.tell("ai-said",this.about.findings);const s=this.about.progress?this.state_==="waiting":this.about.looked_at<this.about.units;if(e&&this.settings.always&&s&&this.settings.can)return void this.begin();this.error=""}catch(s){this.error=s instanceof v?s.message:String(s)}(this.state_==="running"||this.state_==="waiting")&&this.isConnected&&(this.timer=window.setTimeout(()=>{this.load()},ci))}async begin(){this.error="";try{await p.repos.beginAi(this.rid,this.ref)}catch(e){this.error=e instanceof v?e.message:String(e);return}await this.load()}async pause(){await p.repos.pauseAi(this.rid,this.ref).catch(()=>{}),await this.load()}render(){const{settings:e,about:t}=this;if(!e)return l;if(!e.url)return r`<p class="hint" style="margin:0 2px 16px">
        A language model can read the code as well and say what it notices. Name a server for that on
        the Settings tab.
      </p>`;const s=this.state_==="running"||this.state_==="waiting",i=!!t&&t.units>0&&t.looked_at>=t.units;return r`<section class="card group">
      <header>
        <h2 class="grow">Porthole: what an AI says about it</h2>
        ${s?r`<button class="small" @click=${this.pause}>Pause</button>`:t&&!i&&t.units?r`<button class="small" ?disabled=${!e.can} @click=${this.begin}>
                ${this.state_==="paused"||t.looked_at?"Go on":"Have it read the code"}
              </button>`:l}
      </header>
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${e.can?l:r`<div class="banner warn">Node.js is missing here, which this needs.</div>`}
      ${t?this.renderProgress(t,s):l}
      ${t?.looked_at||t?.progress?.missed.length?this.renderWorth(t):l}
      ${t?.findings.map(a=>this.renderOne(a))}
      ${t?.looked_at?this.renderFiles(t):l}
    </section>`}renderProgress(e,t){const s=e.progress;if(s?.state==="failed")return r`<div class="banner bad">It stopped: ${s.why}</div>`;if(!t&&this.state_!=="paused")return e.looked_at?l:r`<p class="hint">
            ${e.units?r`${this.settings.model} would read ${e.units===1?"one piece":`${e.units} pieces`}
                  of code, ${e.lines} lines. The code goes to ${new URL(this.settings.url).host} for that.`:"There is no code in it to read."}
          </p>`;const i=s.units?Math.round(s.done/s.units*100):0;return r`<div style="margin:4px 0 12px">
      <div
        class="bar" role="progressbar" aria-label="Reading the code"
        aria-valuemin="0" aria-valuemax="100" aria-valuenow=${i}
      ><div style="width:${i}%"></div></div>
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
              ${t.map(s=>r`<li><span class="mono">${s.file}</span> ${s.doubts.map(i=>mi[i]??i).join(", and ")}</li>`)}
            </ul>
          </div>`:l}
      ${e.progress?.missed.length?r`<div class="banner warn">
            It has said nothing about ${e.progress.missed.map((s,i)=>r`${i?", ":""}<span class="mono" title=${s.why}>${s.file}</span>`)}: ${e.progress.missed[0].why}
          </div>`:l}
      ${e.unread.length?r`<p class="hint">Cannot be read by it: ${e.unread.join(", ")}.</p>`:l}
    `}renderOne(e){const[t,s]=pi[e.severity];return r`<div class="perm">
      <div>
        <h3>${e.message}</h3>
        <p>${e.data.details} ${e.data.sure?ui[e.data.sure]:l}</p>
        ${e.data.about_means?r`<p class="hint">About what was found without it: ${e.data.about_means}</p>`:l}
        <button class="link mono" @click=${()=>this.tell("show-code",Re(e))}>
          ${xe(Re(e))}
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
    </details>`}tell(e,t){this.dispatchEvent(new CustomEvent(e,{detail:t,bubbles:!0,composed:!0}))}};he.styles=[A,S,me,R`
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
    `];F([b()],he.prototype,"rid",2);F([b()],he.prototype,"ref",2);F([c()],he.prototype,"settings",2);F([c()],he.prototype,"about",2);F([c()],he.prototype,"error",2);he=F([y("psm-ai")],he);let ce=class extends w{constructor(){super(...arguments),this.models=[],this.busy=!1,this.error="",this.notice=""}connectedCallback(){super.connectedCallback(),p.ai.settings().then(e=>this.kept=e).catch(()=>{})}render(){const e=this.kept;if(!e)return l;const t=e.thinking===null?"":e.thinking?"on":"off";return r`<div class="card">
      <h2>Porthole: an AI that reads the code</h2>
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
    </div>`}get form(){return new FormData(this.renderRoot.querySelector("form"))}async does(e){this.busy=!0,this.error=this.notice="";try{await e()}catch(t){this.error=t instanceof v?t.message:String(t)}this.busy=!1}onModels(){const{form:e}=this;this.does(async()=>{const t=await p.ai.models(String(e.get("url")),String(e.get("key")));this.models=t.models,this.kept={...this.kept,url:String(e.get("url"))},this.notice=t.models.length?`It serves ${t.models.join(", ")}.`:"It serves nothing."})}onSave(e){e.preventDefault();const{form:t}=this,s=String(t.get("key")),i=String(t.get("thinking"));this.does(async()=>{this.kept=await p.ai.save({url:t.get("url"),model:t.get("model"),thinking:i?i==="on":null,always:t.has("always"),...s?{key:s}:{}}),this.notice=`Saved. ${this.kept.model} will be asked.`})}onForget(){this.does(async()=>{this.kept=await p.ai.save({url:""}),this.models=[]})}};ce.styles=[A,S];F([c()],ce.prototype,"kept",2);F([c()],ce.prototype,"models",2);F([c()],ce.prototype,"busy",2);F([c()],ce.prototype,"error",2);F([c()],ce.prototype,"notice",2);ce=F([y("psm-ai-settings")],ce);const fi=le`<path d="M2 2h5.5l6.5 6.5-5.5 5.5L2 7.5z"/><circle cx="5.2" cy="5.2" r="0.9"/>`,$i=le`<circle cx="4.5" cy="3.5" r="1.8"/><circle cx="4.5" cy="12.5" r="1.8"/><circle cx="11.5" cy="5" r="1.8"/><path d="M4.5 5.3v5.4M11.5 6.8c0 2.6-3 2.4-7 3.9"/>`;function rs(e,t){const s=t?e.names[t]:void 0;if(!s)return[];const i=s.tags.slice(0,1).map(a=>({kind:"tag",name:a}));return s.behind?i.push({kind:"branch",name:s.behind.branch,behind:s.behind.by}):s.branches.length&&(e.follows||!i.length)&&i.push({kind:"branch",name:s.branches[0]}),i}const bi=e=>e.behind?`${e.name}, ${e.behind} behind`:e.name;function vi(e,t){const s=[`Commit ${e}`];if(t.tags.length&&s.push(`Tagged ${t.tags.join(", ")}`),t.branches.length&&s.push(`Newest commit of ${t.branches.join(", ")}`),t.behind){const{branch:i,by:a}=t.behind;s.push(`${i} has ${a===1?"one newer commit":`${a} newer commits`}`)}return s.join(`
`)}function de(e,t,s){const i=t?e.names[t]:void 0;return!t||!i?r`<span class="version">${s??""}</span>`:r`<span class="version" title=${vi(t,i)}>${rs(e,t).map(a=>r`<span class="one"
        ><svg viewBox="0 0 16 16" role="img" aria-label=${a.kind}>${a.kind==="tag"?fi:$i}</svg
        ><span class="name">${a.name}</span>${a.behind?` ${a.behind} behind`:l}</span
      > `)}<span class="sha">${t.slice(0,7)}</span></span>`}function os(e,t,s){const i=rs(e,t).map(bi);return!t||!i.length?s??"":`${i.join(", ")} (${t.slice(0,7)})`}function ls(e){if(e.ref_kind==="branch")return`Follows ${e.pinned_ref??e.follows??"the default branch"}`;if(!e.pinned)return"Follows releases";const t=e.installed_ref?e.names[e.installed_ref]:void 0;return e.pinned_ref===e.installed_ref||t?.tags.includes(e.pinned_ref??"")?"Pinned":`Pinned to ${e.pinned_label??e.pinned_ref}`}function ds(e){if(!e.installed)return l;const t=e.pinned?"It stays at this version until you say otherwise. Newer ones are only reported.":`${e.ref_kind==="branch"?"Each new commit of the branch":"Each new release"} is ${e.auto_update?"installed by itself":"offered as an update"}.`;return r`<span class="pill plain" title=${t}>${ls(e)}</span>`}var wi=Object.defineProperty,yi=Object.getOwnPropertyDescriptor,Ce=(e,t,s,i)=>{for(var a=i>1?void 0:i?yi(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&wi(t,s,a),a};const jt=7;function ki(e){return e==null?"not seen":e<1/24?"under an hour":e<2?`${Math.floor(e*24)} hours`:`${e.toFixed(1)} days`}function Lt(e,t){return!!e.min_age_days&&t.eligible===!1&&!t.exempt}function Xe(e,t){return e.kind!==t.kind?e.kind==="tag"?-1:1:e.kind==="tag"?0:(t.since??t.first_seen??"").localeCompare(e.since??e.first_seen??"")}let ve=class extends ae{constructor(){super(...arguments),this.credentials=[],this.refs=[],this.exceptionDraft=""}async load(){this.refs=await p.repos.refs(this.repo.id),this.dispatchEvent(new CustomEvent("changed",{bubbles:!0,composed:!0}))}render(){const e=this.repo,t=this.busy!=="";return r`
      ${this.renderSaid()} ${this.leaving?this.renderLeaving(e,this.leaving):l}
      ${this.renderDetails(e)}
      <div class="card">
        <div class="row">
          <span class="hint grow">Last checked ${K(e.last_checked)}</span>
          <button ?disabled=${t} @click=${()=>this.refresh(e)}>Check for an update</button>
          ${e.installed?r`<button ?disabled=${t} @click=${()=>this.leave(e,!1)}>Uninstall</button>`:l}
          <button class="danger" ?disabled=${t} @click=${()=>this.leave(e,!0)}>Remove</button>
        </div>
      </div>
    `}renderDetails(e){const t=this.refs,s=t.filter(a=>a.kind==="branch"),i=e.ref_kind==="branch";return r`
      <div class="card">
        <dl>
          <dt>URL</dt><dd class="mono">${e.url}</dd>
          <dt>Installed</dt>
          <dd>${e.installed?de(e,e.installed_ref,e.installed_version):"nothing"}</dd>
          <dt>Tracking</dt><dd>${ls(e)}</dd>
          <dt>Last checked</dt><dd>${e.last_checked??"never"}</dd>
        </dl>

        <h4>Source</h4>
        <div class="grid2">
          <label>
            <span>Credential</span>
            <select @change=${a=>this.patch(e,{credential_id:a.target.value})}>
              <option value="" ?selected=${!e.credential_id}>none</option>
              ${this.credentials.map(a=>r`<option value=${a.id} ?selected=${a.id===e.credential_id}>
                  ${a.label}
                </option>`)}
            </select>
          </label>

          <label>
            <span>Release channel</span>
            <select
              @change=${a=>this.patch(e,{ref_kind:a.target.value,clear_pin:!0})}
            >
              <option value="tag" ?selected=${!i}>newest tag</option>
              <option value="branch" ?selected=${i}>rolling, follow a branch</option>
            </select>
          </label>
        </div>

        <h4>Version</h4>
        <div class="grid2">
          ${i?r`<label>
                <span>Branch to follow</span>
                <select
                  @change=${a=>this.patch(e,{pinned_ref:a.target.value})}
                >
                  <option value="">default branch</option>
                  ${s.map(a=>r`<option value=${a.name} ?selected=${a.name===e.pinned_ref}>
                      ${a.name}
                    </option>`)}
                </select>
              </label>`:r`<label>
                <span>Pin to a tag</span>
                <select
                  @change=${a=>{const n=a.target.value;this.patch(e,n?{pinned_ref:n}:{clear_pin:!0})}}
                >
                  <option value="" ?selected=${!e.pinned_ref}>track the newest</option>
                  ${e.pinned_ref&&!t.some(a=>a.kind==="tag"&&a.name===e.pinned_ref)?r`<option value=${e.pinned_ref} selected>
                        ${e.pinned_label??e.pinned_ref}
                      </option>`:l}
                  ${[...t].filter(a=>a.kind==="tag").sort(Xe).map(a=>r`<option value=${a.name} ?selected=${a.name===e.pinned_ref}>
                        ${a.name}${Lt(e,a)?` (held until ${K(a.eligible_at)})`:""}
                      </option>`)}
                </select>
              </label>`}

          <label>
            <span>Install a specific ref now</span>
            <select @change=${a=>{const n=a.target.value;n&&this.go({page:"review",id:e.id,ref:n})}}>
              <option value="">choose a ref…</option>
              ${[...t].sort(Xe).map(a=>r`<option value=${a.name}>
                  ${a.name} (${a.kind}${Lt(e,a)?`, held until ${K(a.eligible_at)}`:""})
                </option>`)}
            </select>
          </label>
        </div>

        ${i?r`<p class="hint" style="margin:0">
              A rolling repository updates whenever the branch moves, so the version shown is
              the branch and its head commit.
            </p>`:r`<form @submit=${a=>this.pinCommit(a,e)}>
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
            @change=${a=>this.patch(e,{auto_update:a.target.checked})}
          />
          Install updates automatically${e.pinned?" (not while pinned)":""}
        </label>
        ${e.category==="integration"?r`<label class="inline">
              <input
                type="checkbox"
                .checked=${e.hot_reload}
                @change=${a=>this.patch(e,{hot_reload:a.target.checked})}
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
          @change=${s=>this.patch(e,{min_age_days:s.target.checked?jt:null})}
        />
        Only install releases public for at least
        <input
          type="number"
          min="1"
          max="3650"
          style="width:5em; padding:4px 8px"
          .value=${String(e.min_age_days??jt)}
          ?disabled=${!t}
          @change=${s=>{const i=Number.parseInt(s.target.value,10);i>0&&this.patch(e,{min_age_days:i})}}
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
                <td>${K(t.added_at)}</td>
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
          ${[...t].sort(Xe).map(i=>r`<tr>
              <td>${i.name} <span class="hint">${i.kind}</span></td>
              <td class="mono" style="white-space:nowrap" title=${i.sha}>${i.sha.slice(0,7)}</td>
              <td
                title=${i.source==="release"?`released ${K(i.published_at)}`:`first seen ${K(i.first_seen)}`}
              >
                ${ki(i.age_days)}${i.source==="release"?" (release)":""}
              </td>
              ${s?r`<td>
                    ${i.exempt?r`<span class="pill ok">exception</span>`:i.eligible?r`<span class="pill ok">old enough</span>`:r`<div class="row" style="gap:6px">
                            <span class="pill warn">until ${K(i.eligible_at)}</span>
                            <button
                              class="small"
                              title="Fill in the exception form with this commit"
                              @click=${()=>this.exceptionDraft=i.sha}
                            >
                              Allow early…
                            </button>
                          </div>`}
                  </td>`:l}
            </tr>`)}
        </table>
      </div>
    `}refresh(e){this.act(e.id,()=>p.repos.refresh(e.id),`Checked ${e.slug}`)}async leave(e,t){if(e.category==="integration"&&e.installed){this.busy=e.id,this.error=this.notice="";try{const s=await p.repos.entries(e.id);if(s.entries.length){this.leaving={forget:t,found:s};return}}catch(s){this.error=`What is set up for ${e.slug} could not be found out, and nothing was removed: ${je(s)}`;return}finally{this.busy=""}}this.leaveNow(e,t,!1)}leaveNow(e,t,s){this.act(e.id,async()=>{const{modified:i}=t?await p.repos.remove(e.id,s):await p.repos.uninstall(e.id,s);if(i.length)throw new v(409,"Modified",`Locally modified files were left alone: ${i.join(", ")}`);this.leaving=void 0,t&&this.go({page:"list"},!0)},`${t?"Removed":"Uninstalled"} ${e.slug}`)}renderLeaving(e,{forget:t,found:s}){const i=this.busy!=="",a=s.entries.map(n=>`${n.title}${n.entities?` (${n.entities} ${n.entities===1?"entity":"entities"})`:""}`);return r`
      <div class="card">
        <h3>${t?"Remove":"Uninstall"} ${e.slug}</h3>
        <p class="hint" style="margin:4px 0 0">It is set up in Home Assistant as ${a.join(", ")}.</p>
        <div class="grid2" style="margin-top:12px; gap:16px">
          <div>
            <h4 style="margin-top:0">Remove the code only</h4>
            <p class="hint" style="margin:0 0 10px">
              Settings, keys and passwords stay in Home Assistant, and so do its entities, which
              show as unavailable until it is installed again. It then goes on where it was.
            </p>
            <button class="primary" ?disabled=${i} @click=${()=>this.leaveNow(e,t,!1)}>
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
            <button class="danger" ?disabled=${i} @click=${()=>this.leaveNow(e,t,!0)}>
              Remove everything
            </button>
          </div>
        </div>
        <div class="actions">
          <button ?disabled=${i} @click=${()=>this.leaving=void 0}>Cancel</button>
        </div>
      </div>
    `}patch(e,t){this.act(e.id,()=>p.repos.patch(e.id,t),"Saved")}pinCommit(e,t){e.preventDefault();const s=e.target,i=String(new FormData(s).get("sha")??"").trim();i&&this.act(t.id,async()=>{const a=await p.repos.patch(t.id,{pinned_ref:i});return s.reset(),a},a=>`Pinned ${t.slug} to ${a.pinned_label??a.pinned_ref}`)}addException(e,t){e.preventDefault();const s=e.target,i=new FormData(s),a=String(i.get("sha")??"").trim(),n=String(i.get("note")??"").trim();a&&this.act(t.id,async()=>{await p.repos.addException(t.id,a,n),s.reset(),this.exceptionDraft=""},`Exception added: ${a.slice(0,12)} can be installed now`)}removeException(e,t){this.act(e.id,()=>p.repos.removeException(e.id,t),`Exception for ${t.slice(0,12)} removed`)}};Ce([b({attribute:!1})],ve.prototype,"repo",2);Ce([b({attribute:!1})],ve.prototype,"credentials",2);Ce([c()],ve.prototype,"refs",2);Ce([c()],ve.prototype,"exceptionDraft",2);Ce([c()],ve.prototype,"leaving",2);ve=Ce([y("psm-source-view")],ve);var xi=Object.defineProperty,_i=Object.getOwnPropertyDescriptor,_=(e,t,s,i)=>{for(var a=i>1?void 0:i?_i(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&xi(t,s,a),a};const Ai=[["day","Day"],["week","Week"],["months","Two months"],["years","Two years"]];function we(e){return e==null?"–":`${e<9.95?e.toFixed(1):Math.round(e)}%`}function Z(e){if(e==null)return"–";const t=e/1048576;return t>=999.5?`${(t/1024).toFixed(1)} GB`:`${t<9.95?t.toFixed(1):Math.round(t)} MB`}function hs(e,t){const s=new Date(e*1e3);return t>=86400?s.toLocaleDateString(void 0,{dateStyle:"medium"}):s.toLocaleString(void 0,{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})}function Si(e,t){const s=[1,2,2.5,5,10],i=10**Math.floor(Math.log10(Math.max(e/t,1e-9)));return s.map(a=>a*i*t).find(a=>a>=e*.9999)??e}let q=class extends w{constructor(){super(...arguments),this.name="",this.which=1,this.format=we,this.unit=1,this.usual=null,this.at=null,this.width=600}connectedCallback(){super.connectedCallback(),this.watching=new ResizeObserver(([e])=>this.width=Math.max(260,e.contentRect.width)),this.watching.observe(this)}disconnectedCallback(){super.disconnectedCallback(),this.watching?.disconnect()}get points(){return this.over.points.filter(e=>e[this.which]!==null)}render(){const{over:e,width:t,which:s}=this,[i,a,n,o,d]=[54,8,8,104,20],h=this.points;if(!h.length)return r`<div class="head"><span class="hint">${this.name}</span></div>
        <p class="hint" style="margin:0">Nothing has been measured in this time.</p>`;const u=Si(Math.max(...h.map($=>$[s]),this.usual??0,this.unit),this.unit),f=$=>i+($-e.from)/(e.to-e.from)*(t-i-a),g=$=>n+o-$/u*o,T=this.at===null?void 0:Ci(h,this.at),z=h[h.length-1],X=T??z,Ue=[];for(const $ of h){const I=Ue[Ue.length-1];I&&$[0]-I[I.length-1][0]<e.span*2.5?I.push($):Ue.push([$])}const mt=$=>$.map((I,Ke)=>`${Ke?"L":"M"}${f(I[0]).toFixed(1)} ${g(I[s]).toFixed(1)}`).join("");return r`
      <div class="head">
        <span class="hint">${this.name}</span>
        <b>${this.format(X[s])}</b>
        <span class="hint">${T?hs(T[0],e.span):e.span<3600?"now":"the last of these"}</span>
        ${this.usual===null?l:r`<span class="hint">usually below ${this.format(this.usual)}</span>`}
      </div>
      <svg
        viewBox="0 0 ${t} ${n+o+d}" height=${n+o+d} role="img" tabindex="0"
        aria-label="${this.name}: ${this.format(z[s])}, at most ${this.format(Math.max(...h.map($=>$[s])))} in this time"
        @pointermove=${$=>{const I=$.currentTarget.getBoundingClientRect();this.tell(e.from+($.clientX-I.left-i)/(t-i-a)*(e.to-e.from))}}
        @pointerleave=${()=>this.tell(null)}
        @blur=${()=>this.tell(null)}
        @keydown=${$=>{const I={ArrowLeft:-1,ArrowRight:1}[$.key];if(!I)return;$.preventDefault();const Ke=h[Math.min(Math.max(h.indexOf(X)+I,0),h.length-1)];this.tell(Ke[0])}}
      >
        ${[0,.5,1].map($=>le`<line class="grid" x1=${i} x2=${t-a} y1=${g(u*$)} y2=${g(u*$)}></line>
            <text x=${i-8} y=${g(u*$)+4} text-anchor="end">${this.format(u*$).replace(".0","")}</text>`)}
        ${Ti(e,t<480?3:6).map(([$,I])=>le`<text x=${f($)} y=${n+o+15} text-anchor="middle">${I}</text>`)}
        ${this.usual===null?l:le`<line class="usual" x1=${i} x2=${t-a} y1=${g(this.usual)} y2=${g(this.usual)}></line>`}
        ${Ue.map($=>le`<path class="area" d="${mt($)}L${f($[$.length-1][0]).toFixed(1)} ${g(0)}L${f($[0][0]).toFixed(1)} ${g(0)}Z"></path>
            <path class="line" d=${mt($)}></path>`)}
        ${T?le`<line class="at" x1=${f(T[0])} x2=${f(T[0])} y1=${n} y2=${n+o}></line>`:l}
        <circle cx=${f(X[0])} cy=${g(X[s])} r="5"></circle>
      </svg>
    `}tell(e){this.dispatchEvent(new CustomEvent("at",{detail:e}))}};q.styles=[A,S,R`
      :host {
        display: block;
        margin: 0 0 18px;
      }
      .head {
        display: flex;
        flex-wrap: wrap;
        gap: 2px 12px;
        align-items: baseline;
        margin-bottom: 4px;
      }
      .head b {
        font-size: 18px;
        font-variant-numeric: tabular-nums;
      }
      svg {
        display: block;
        width: 100%;
        touch-action: pan-y;
        border-radius: 6px;
      }
      text {
        font: 11px system-ui, sans-serif;
        fill: var(--psm-muted);
      }
      .grid {
        stroke: var(--psm-line);
        stroke-width: 1;
      }
      .line {
        fill: none;
        stroke: var(--psm-accent);
        stroke-width: 2;
        stroke-linejoin: round;
        stroke-linecap: round;
      }
      .area {
        fill: var(--psm-accent);
        opacity: 0.1;
      }
      .usual {
        stroke: var(--psm-muted);
        stroke-width: 1.5;
        stroke-dasharray: 6 4;
      }
      .at {
        stroke: var(--psm-fg);
        stroke-width: 1;
        opacity: 0.5;
      }
      circle {
        fill: var(--psm-accent);
        stroke: var(--psm-card);
        stroke-width: 2;
      }
    `];_([b()],q.prototype,"name",2);_([b({attribute:!1})],q.prototype,"over",2);_([b({type:Number})],q.prototype,"which",2);_([b({attribute:!1})],q.prototype,"format",2);_([b({type:Number})],q.prototype,"unit",2);_([b({attribute:!1})],q.prototype,"usual",2);_([b({attribute:!1})],q.prototype,"at",2);_([c()],q.prototype,"width",2);q=_([y("psm-trend")],q);function Ci(e,t){return e.reduce((s,i)=>Math.abs(i[0]-t)<Math.abs(s[0]-t)?i:s)}function Ti(e,t){const s=e.to-e.from,i=s>200*86400,a=[],n=new Date(e.from*1e3);for(n.setMinutes(0,0,0),s>2*86400&&n.setHours(0),i&&n.setDate(1);n.getTime()/1e3<e.to;){const d=n.getTime()/1e3;if(d>e.from+s*.02&&d<e.to-s*.02){const h=i?n.toLocaleDateString(void 0,{month:"short",year:"2-digit"}):s>172800?n.toLocaleDateString(void 0,{day:"numeric",month:"short"}):n.toLocaleTimeString(void 0,{hour:"2-digit",minute:"2-digit"});a.push([d,h])}i?n.setMonth(n.getMonth()+1):s>2*86400?n.setDate(n.getDate()+1):n.setHours(n.getHours()+1)}const o=Math.ceil(a.length/t);return a.filter((d,h)=>h%o===0)}let ie=class extends w{constructor(){super(...arguments),this.domains=[],this.over=new Map,this.range="week",this.at=null,this.error=""}connectedCallback(){super.connectedCallback(),this.load(),this.timer=window.setInterval(()=>{this.load()},6e4)}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this.timer)}async load(){try{this.uses=await p.usage.about();const e=this.domains.filter(i=>this.uses.extensions[i]),t=this.range,s=await Promise.all(e.map(i=>p.usage.over(i,t)));if(t!==this.range)return;this.over=new Map(e.map((i,a)=>[i,s[a]])),this.error=""}catch(e){this.error=e instanceof v?e.message:String(e)}}render(){const e=this.domains.filter(t=>this.uses?.extensions[t]);return r`
      ${this.error?r`<div class="banner bad">${this.error}</div>`:l}
      ${this.uses&&!e.length?r`<div class="card empty">
            Nothing has been measured yet. That begins a few minutes after it is started, and takes the current
            helper (Settings tab).
          </div>`:e.map(t=>this.renderOne(t,this.uses.extensions[t],e.length>1))}
    `}renderOne(e,t,s){const i=this.over.get(e),a=this.uses.machine,n=(o,d,h,u,f)=>r`<psm-trend
        .name=${o} .over=${i} .which=${d} .format=${h} .unit=${u} .usual=${f} .at=${this.at}
        @at=${g=>this.at=g.detail}
      ></psm-trend>`;return r`<section class="card">
      <div class="row" style="margin-bottom:10px">
        <h2 class="grow">${s?t.name:"What it uses"}</h2>
        <div class="row" role="group" aria-label="Time" style="gap:4px">
          ${Ai.map(([o,d])=>r`<button
              class="small" aria-pressed=${this.range===o}
              style=${this.range===o?"border-color:var(--psm-accent); color:var(--psm-accent)":""}
              @click=${()=>{this.range=o,this.at=null,this.load()}}
            >${d}</button>`)}
        </div>
      </div>
      ${t.unusual.map(o=>r`<div class="banner warn"><b>More than usual.</b> ${o.text}.</div>`)}
      ${i?r`
            ${n(`Processor, of one${a.processors?` out of ${a.processors}`:""}`,1,we,1,t.usual.cpu)}
            ${n("Memory",2,Z,1048576,t.usual.memory)} ${n("Disk",3,Z,1048576,null)}
            <p class="hint" style="margin:0">
              With all programs that it starts. The disk is its own folder, its Python packages, what it keeps in
              Home Assistant's storage and its temporary files${t.whole?"":", and there is more than was counted"}.
              Not counted is what it writes into folders that you share with it, and what its entities take in Home
              Assistant's database.
            </p>
            ${this.renderTable(i)}
          `:l}
    </section>`}renderTable(e){const t=[...e.points].reverse().slice(0,100);return r`<details style="margin-top:10px">
      <summary>As a table${e.points.length>t.length?", the last 100":""}</summary>
      <div class="scroll">
        <table class="list">
          <thead><tr><th>Time</th><th>Processor</th><th>Memory</th><th>Disk</th></tr></thead>
          <tbody>
            ${t.map(s=>r`<tr>
                <td>${hs(s[0],e.span)}</td><td>${we(s[1])}</td><td>${Z(s[2])}</td><td>${Z(s[3])}</td>
              </tr>`)}
          </tbody>
        </table>
      </div>
    </details>`}};ie.styles=[A,S];_([b({attribute:!1})],ie.prototype,"domains",2);_([c()],ie.prototype,"uses",2);_([c()],ie.prototype,"over",2);_([c()],ie.prototype,"range",2);_([c()],ie.prototype,"at",2);_([c()],ie.prototype,"error",2);ie=_([y("psm-usage")],ie);let qe=class extends w{render(){const e=Object.entries(this.uses?.extensions??{});if(!e.length)return l;const{machine:t}=this.uses,s=a=>{const n=e.map(([,o])=>a(o)).filter(o=>o!==null);return n.length?n.reduce((o,d)=>o+d,0):null},i=a=>a.unusual.length?1:0;return e.sort(([,a],[,n])=>i(n)-i(a)||(n.cpu??0)-(a.cpu??0)),r`<div class="card">
      <h2>What they use</h2>
      <p class="hint">
        Together ${we(s(a=>a.cpu))} of one processor${t.processors?` (there are ${t.processors})`:""},
        ${Z(s(a=>a.memory))} of memory${t.memory?` out of ${Z(t.memory)}`:""} and
        ${Z(s(a=>a.disk))} on the disk${t.free?`, which has ${Z(t.free)} free`:""}.
        Only of those that run in a process of their own.
      </p>
      <div class="wide">
        <table class="list">
          <thead>
            <tr>
              <th>Extension</th><th class="n">Processor</th><th class="n">Memory</th><th class="n">Disk</th>
              <th class="week">Processor, last 7 days</th>
            </tr>
          </thead>
          <tbody>
            ${e.map(([a,n])=>r`<tr>
                <td>
                  <button class="link" @click=${()=>this.open(a)}>${n.name}</button>
                  ${n.running?l:r`<span class="hint">not running</span>`}
                  ${n.unusual.map(o=>r`<div style="margin-top:2px"><span class="pill warn">More than usual</span>
                      <span class="hint">${o.text}</span></div>`)}
                </td>
                <td class="n">${we(n.cpu)}</td><td class="n">${Z(n.memory)}</td><td class="n">${Z(n.disk)}</td>
                <td class="week">${Ei(n)}</td>
              </tr>`)}
          </tbody>
        </table>
      </div>
    </div>`}open(e){this.dispatchEvent(new CustomEvent("open-usage",{detail:e}))}};qe.styles=[A,S,R`
      .wide {
        overflow-x: auto;
      }
      td.n,
      th.n {
        text-align: right;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      polyline {
        fill: none;
        stroke: var(--psm-accent);
        stroke-width: 1.5;
        stroke-linejoin: round;
      }
      .now {
        fill: var(--psm-accent);
      }
      @media (max-width: 600px) {
        .week {
          display: none;
        }
      }
    `];_([b({attribute:!1})],qe.prototype,"uses",2);qe=_([y("psm-usage-table")],qe);function Ei(e){const t=e.week.filter(d=>d[1]!==null);if(t.length<2)return r`<span class="hint">not known yet</span>`;const[s,i]=[t[0][0],t[t.length-1][0]],a=Math.max(...t.map(d=>d[1]),1),n=d=>3+(d-s)/(i-s)*134,o=d=>25-d/a*21;return r`<svg width="140" height="28" role="img" aria-label="At most ${we(a)} in the last 7 days">
    <title>At most ${we(a)}</title>
    ${le`<polyline points=${t.map(d=>`${n(d[0]).toFixed(1)},${o(d[1]).toFixed(1)}`).join(" ")}></polyline>
      <circle class="now" cx=${n(i)} cy=${o(t[t.length-1][1])} r="2.5"></circle>`}
  </svg>`}var Pi=Object.defineProperty,Oi=Object.getOwnPropertyDescriptor,C=(e,t,s,i)=>{for(var a=i>1?void 0:i?Oi(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&Pi(t,s,a),a};const Ii={asking:0,allowed:1,denied:2,never:3};let x=class extends ae{constructor(){super(...arguments),this.rid="",this.ai=[],this.tab="permissions",this.said="",this.credentials=[],this.processes={},this.machines=[],this.events=[],this.errors={}}async load(){const e=await p.repos.list();if(this.repo=e.find(t=>t.id===this.rid),!this.repo)return this.go({page:"list"},!0);this.options??=await p.access(),this.repo.installed&&await Promise.all([this.loadPermissions(),p.helper.status().then(t=>this.helper=t),p.repos.process(this.rid).then(t=>this.processes=t,()=>this.processes={}),p.machines.list().then(t=>this.machines=t.machines,()=>this.machines=[]),p.history().then(t=>this.events=t,()=>this.events=[]),p.errors.about().then(t=>this.errors=t,()=>this.errors={})])}async loadPermissions(){this.one=await p.repos.permissions(this.rid),this.one.reading&&setTimeout(()=>{this.isConnected&&this.loadPermissions().catch(()=>{})},1e3)}connectedCallback(){super.connectedCallback(),this.notice=this.said,this.addEventListener("show-code",e=>{this.show(e.detail)}),this.addEventListener("ask-somebody",e=>{this.askSomebody(e.detail)}),this.addEventListener("changed",()=>{this.begin()})}show(e){return this.code.show(this.rid,e,this.repo?.installed_ref??void 0)}askSomebody(e){return this.code.ask(this.rid,this.repo?.installed_ref??void 0,e)}render(){const e=this.repo;if(!e||!this.options)return r`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;const t=[["permissions","Permissions"],["source","Source and versions"],...e.isolation_active?[["usage","What it uses"]]:[]];return r`
      <p style="margin:0 0 10px">
        <button class="link" @click=${()=>this.go({page:"list"})}>‹ All extensions</button>
      </p>
      ${this.renderSaid()} ${this.renderTop(e)} ${this.renderErrors()}
      ${e.installed?r`<div class="row" role="tablist" style="margin:0 0 12px; border-bottom:1px solid var(--psm-line)">
            ${t.map(([s,i])=>r`<button
                role="tab"
                aria-selected=${this.tab===s?"true":"false"}
                style="border:0; border-radius:0; border-bottom:2px solid ${this.tab===s?"var(--psm-accent)":"transparent"}"
                @click=${()=>this.go({page:"extension",id:this.rid,tab:s})}
              >${i}</button>`)}
          </div>`:l}
      ${this.tab==="source"||!e.installed?r`<psm-source-view .repo=${e} .credentials=${this.credentials}></psm-source-view>`:this.tab==="usage"&&this.one?r`<psm-usage .domains=${this.one.domains}></psm-usage>`:this.renderPermissions(e)}
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `}renderErrors(){return(this.one?.domains??[]).map(e=>{const t=this.errors[e];if(!t)return l;const s=t.errors.length>1;return r`<section class="card group">
        <header>
          <h2 class="grow">${s?"New errors":"A new error"} since ${t.why}</h2>
          <button class="small" @click=${()=>this.knowErrors(e)}>
            ${s?"I know about these":"I know about this"}
          </button>
        </header>
        <p class="hint">
          ${s?"These are from Home Assistant's log, and were not there before. Not each of them means that something does not work.":"This is from Home Assistant's log, and was not there before. It need not mean that something does not work."}
        </p>
        ${t.errors.map(i=>r`<div style="margin-top:10px; overflow-wrap:anywhere">
            <b>${i.message}</b>${i.trouble&&!i.message.includes(i.trouble)?r`<br />${i.trouble}`:l}<br />
            <span class="hint"
              ><code>${i.place}</code>, ${i.times===1?"once":`${i.times} times`},
              ${i.times===1?"":"last "}${new Date(i.last*1e3).toLocaleString(void 0,{dateStyle:"medium",timeStyle:"short"})}${i.why===t.why?"":`, since ${i.why}`}</span
            >
          </div>`)}
      </section>`})}knowErrors(e){return this.act("errors",async()=>{this.errors=await p.errors.known(e)},"")}renderTop(e){const t=this.one,s=this.busy!=="",i=t?.how==="enforced"?Object.values(this.processes).map(a=>{const n=a.memory?`, ${Math.round(a.memory/1048576)} MB`:"";return`${a.running?"running":"not running"} in its own process${a.machine?` on ${a.machine}`:""}${n}`}).join("; "):t?.how==="declared"?"add-on":e.category==="integration"?"inside Home Assistant":e.category;return r`
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>${t?.name??e.name}</h2>
            <p class="hint" style="margin:0">
              ${e.slug} ·
              ${e.installed?r`${de(e,e.installed_ref,e.installed_version)} ${ds(e)}`:"not installed"}${i?` · ${i}`:""}
            </p>
          </div>
          ${e.installed?r`<span class="hint">
                  ${e.update_available?l:r`<b>Up to date</b>, `}${as(e)}
                </span>
                <button ?disabled=${s} @click=${this.checkAgain}>
                  ${this.busy==="check"?"Checking…":"Check again"}
                </button>`:this.renderDo(e)}
        </div>
        ${this.busy===e.id&&this.reading?r`<div style="margin-top:12px">${Ie(this.reading)}</div>`:e.installed&&e.update_available?r`<div class="banner ${e.changes_nothing?"":"ok"} row" style="margin:12px 0 0">
                <span class="grow">
                  <b>${e.changes_nothing?"Nothing here changes with":"Update available:"}
                    ${de(e,e.available_ref,e.available_version)}</b>${e.pinned?`, and it is pinned to ${e.pinned_label??e.pinned_ref}`:""}${e.changes_nothing?r`<br />${is}`:l}
                  ${this.renderChangesLink(e)}
                </span>
                ${this.renderDo(e)}
              </div>`:l}
        ${t?r`<p style="margin:10px 0 0">${ts(t)}</p>`:l}
        ${e.held_back?r`<p class="hint" style="margin:8px 0 0">
              ${de(e,e.held_back.sha,e.held_back.version)} is held back by the minimum release age until
              ${e.held_back.eligible_at?K(e.held_back.eligible_at):"it is old enough"}.
              <button
                class="link"
                @click=${()=>this.go({page:"review",id:e.id,ref:e.held_back.sha??void 0})}
              >
                Look at it already
              </button>
              ${e.held_back.stands_out?.map(a=>r`<br /><span class="pill warn">!</span> ${a}`)}
            </p>`:l}
        ${e.last_error?r`<div class="banner bad" style="margin:10px 0 0">${e.last_error}</div>`:l}
        <label class="inline" style="margin:12px 0 0" title=${es}>
          <input
            type="checkbox"
            ?disabled=${s}
            .checked=${re(this.claim??!!e.own)}
            @change=${a=>this.setOwn(e,a.target.checked)}
          />
          This is my own extension
        </label>
        <p class="hint" style="margin:2px 0 0 26px">
          ${e.own?"Its updates install with one click. Nothing is asked, and it may do everything. The packages it brings along are still looked at.":"Then its updates install with one click, nothing is asked, and it may do everything."}
        </p>
      </div>
    `}renderDo(e){const t=this.busy!=="";return e.own?r`<button class="primary" ?disabled=${t} @click=${()=>this.updateNow(e)}>
        ${e.installed?"Update":"Install"}
      </button>`:r`<button
      class="primary"
      ?disabled=${t}
      @click=${()=>this.go({page:"review",id:e.id,ref:e.available_ref??void 0})}
    >
      ${e.installed?"Review update":"Review and install"}
    </button>`}renderChangesLink(e){if(e.host!=="github.com"||!e.installed_ref||!e.available_ref)return l;const t=`https://github.com/${e.owner}/${e.name}/compare/${e.installed_ref}...${e.available_ref}`;return r`<a href=${t} target="_blank" rel="noreferrer noopener">What has changed</a>`}checkAgain(){this.act("check",()=>p.repos.refresh(this.rid),e=>e.update_available?`There is an update: ${os(e,e.available_ref,e.available_version)}`:"There is nothing newer")}async setOwn(e,t){this.claim=t,await this.act("own",()=>p.repos.setOwn(e.id,t),({note:s})=>s??(t?"It is yours: updates install with one click":"It is treated like one of somebody else's again")),this.claim=void 0}renderPermissions(e){const t=this.one;if(!t)return r`<div class="card"><div class="empty">Loading…</div></div>`;if(t.own)return this.renderOwn(e,t);const s=t.permissions.filter(n=>n.state!=="never"||n.asking.length),i=t.permissions.filter(n=>!s.includes(n)),a=Oe(t);return r`
      ${t.reading?r`<div class="card">
            ${Ie(t.reading)}
            <p class="hint" style="margin:6px 0 0">
              ${t.read?"Below is what is known so far.":"Nothing is known yet."} This is done once for each version.
            </p>
          </div>`:l}
      ${t.how==="none"?this.renderInside(e,t):l}
      ${a?r`<div class="banner" style="background:color-mix(in srgb, var(--psm-accent) 12%, transparent)">
            ${a===1?"One permission is waiting for you to decide. Until then it does not have it.":`${a} permissions are waiting for you to decide. Until then it does not have them.`}
          </div>`:l}
      ${this.options.groups.map(({id:n,title:o})=>{const d=s.filter(h=>se(this.options.permissions,h.id).group===n).sort((h,u)=>Ut(h)-Ut(u));return d.length?r`<section class="card group">
          <header><h2>${o}</h2></header>
          ${d.map(h=>this.renderEntry(t,h))}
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
        @ai-said=${n=>this.ai=n.detail}
      ></psm-ai>
      ${this.renderBlocked(t)}
      ${t.how==="enforced"&&i.length?r`<details class="card">
            <summary>
              <b>Off, and never asked for: ${i.length===1?"1 permission":`${i.length} permissions`}</b>
            </summary>
            ${i.map(n=>this.renderEntry(t,n))}
          </details>`:l}
      ${e.category==="integration"?this.renderProcess(e):l} ${this.renderHistory(t)}
      <div class="card">
        <div class="row">
          <b class="grow">What the marks mean</b>
          ${t.flags.length?l:r`<button class="small" @click=${()=>this.askSomebody()}>Copy a report for an AI</button>`}
        </div>
        <dl style="margin-top:8px">
          ${["enforced","tried","guessed","declared","none"].map(n=>r`<dt>${_e(n)}</dt><dd>${tt[n][1]}</dd>`)}
        </dl>
      </div>
    `}renderOwn(e,t){const s=n=>t.flags.map(o=>({...o,places:o.places.filter(d=>!!d.package===n)})).filter(o=>o.places.length),[i,a]=[s(!0),s(!1)];return r`
      <div class="card">
        <h3>It is yours</h3>
        <p>
          It may do everything that Home Assistant can${t.how==="enforced"?", in a process of its own: it can neither hold up nor bring down Home Assistant, and other extensions in processes of their own cannot get at it":", and runs inside it"}.
        </p>
        ${t.reading?r`<p class="hint">It is installed. Its code is being read to show here what stands out in it.</p>
              ${Ie(t.reading)}`:l}
      </div>
      ${i.length?r`<section class="card group">
            <header><h2>What stands out in the packages that it brings along</h2></header>
            <psm-flags .flags=${i}></psm-flags>
          </section>`:l}
      ${a.length?r`<details class="card">
            <summary><b>What stands out in your own code: ${a.length===1?"1 thing":`${a.length} things`}</b></summary>
            <p class="hint">
              Nothing has to be done about it. The same is looked for in every extension, and much of it is
              ordinary. Libraries that are part of your files count as yours.
            </p>
            <psm-flags .flags=${a}></psm-flags>
          </details>`:l}
      ${Oe(t)?r`<section class="card group">
            <header><h2>It has tried this, which is the machine's and not Home Assistant's</h2></header>
            ${t.permissions.filter(n=>n.asking.length).map(n=>this.renderEntry(t,n))}
          </section>`:l}
      ${this.renderBlocked(t)} ${e.category==="integration"?this.renderProcess(e):l}
      ${this.renderHistory(t)}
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
    </div>`}renderEntry(e,t){const s=se(this.options.permissions,t.id),i=e.how==="enforced",a=this.busy!=="";return r`<div class="perm">
      <div>
        <h3>${s.name}</h3>
        <p class="hint">${s.what}</p>
        ${s.warns&&(t.state==="allowed"||t.asking.length)&&e.category!=="plugin"?r`<div class="note">${s.warns}</div>`:l}
        ${e.how==="declared"&&t.items.length?r`<p class="hint">${t.items.map(n=>n.text).join("; ")}</p>`:l}
        ${i&&t.state==="allowed"?r`<p class="hint">
              ${["see","control","scripts","mqtt","notify","assistant"].includes(t.id)?`Last used ${st(t.used)}`:l}
              ${t.items.some(n=>n.orders)?"It may change a file that Home Assistant takes orders from, and with that do anything that Home Assistant can.":l}
            </p>`:l}
        ${t.asking.length?this.renderAsking(e,t):l}
        ${ns(this.ai,t.id,t.asking.flatMap(n=>n.places??[]),n=>{this.show(n)})}
      </div>
      <div class="act">
        ${_e(t.how)} ${Xt(t)}
        ${e.how==="none"?e.category==="plugin"?r`<span class="pill bad">Cannot be denied</span>`:r`<span class="pill bad">Cannot be denied</span>`:t.asking.length&&t.state!=="allowed"?r`<span class="pill ask">Asking</span>`:Qt(t)}
        ${i?r`<button class="small" ?disabled=${a} @click=${()=>this.edit(t)}>
              ${t.state==="allowed"?"Change…":"Allow…"}
            </button>`:l}
      </div>
    </div>`}renderAsking(e,t){const s=this.busy!=="",i=t.asking.filter(o=>o.how==="tried"),a=t.asking.filter(o=>o.how==="guessed"),n=(o,d)=>{if(!o.length)return l;const h=o.slice(0,8);return r`<div class="want">
        ${_e(d)}
        ${h.map(u=>r`<div style="margin-top:4px">
            ${it(u)}
            ${this.renderWanted(u)}
            ${ct(u.places,f=>{this.show(f)})}
          </div>`)}
        ${o.length>h.length?r`<div class="hint">and ${o.length-h.length} more</div>`:l}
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
      </div>`};return r`${n(i,"tried")}${n(a,"guessed")}`}renderWanted(e){const t=(e.opens??"").toLowerCase(),s=(e.wanted??[]).filter(i=>!t.includes(i.toLowerCase()));return s.length?r`<div class="hint mono">${s.slice(0,4).join(", ")}</div>`:l}canAllow(e){return e.every(t=>t.allowed_by.secret!=="*")}renderBlocked(e){return e.blocked.length?r`<details class="card">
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
          .checked=${re(e.isolated)}
          @change=${s=>this.isolate(e,s.target.checked)}
        />
        In a process of its own (Airlock), which can neither hold up nor bring down Home Assistant
      </label>
      ${Object.values(this.processes).map(s=>r`
          ${s.ended?r`<p class="hint">Last ended ${st(s.ended.at)}: ${s.ended.why}</p>`:l}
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
          ${s.gained?.map(i=>r`<div>+ ${i}</div>`)}
          ${s.lost?.map(i=>r`<div class="hint">− ${i}</div>`)}
        </div>`)}
    </details>`:l}async edit(e,t=[]){const s=se(this.options.permissions,e.id),i=["entities","names"].includes(s.kind)?await p.choices().catch(()=>{}):void 0,a=await this.editor.open({info:s,who:this.one.name,own:this.one.domains,access:t.length?at(te(this.repo.access),t):this.repo.access,options:this.options,choices:i});a&&await this.act(this.rid,async()=>{const{note:n}=await p.repos.setAccess(this.rid,a);return e.asking.length&&await p.repos.refuse(this.rid,e.asking.map(o=>o.name)),n},n=>n?`Saved, but ${n}`:"Saved, and it has started again with that")}allow(e,t){const s=se(this.options.permissions,e.id),i=t.some(a=>a.allowed_by.write&&a.opens?.includes("anything"));if(s.group==="all"||i||t.some(a=>Object.values(a.allowed_by).includes("*")))return void this.edit(e,t);this.act(this.rid,()=>p.repos.allow(this.rid,t.map(a=>a.allowed_by)),({note:a})=>a?`Saved, but ${a}`:"Allowed, and it has started again with that")}refuse(e){this.act(this.rid,()=>p.repos.refuse(this.rid,e.map(t=>t.name)),"It stays denied, and you are not asked again")}async isolate(e,t){if(t&&!e.access&&!e.own)return await this.act(e.id,()=>p.repos.patch(e.id,{isolated:t}),""),this.go({page:"review",id:e.id,ref:e.installed_ref??void 0});if(!t&&!e.own)return this.go({page:"review",id:e.id,ref:e.installed_ref??void 0,inside:!0});await this.act(e.id,async()=>(await p.repos.patch(e.id,{isolated:t}),await p.repos.install(e.id,e.installed_ref??void 0)),s=>ut(e,s))}move(e,t){this.act(e.id,()=>p.repos.setMachine(e.id,t),({note:s})=>s?`Saved, but ${s}`:`It runs on ${t??"this machine"} now`)}};C([b()],x.prototype,"rid",2);C([c()],x.prototype,"ai",2);C([b()],x.prototype,"tab",2);C([b()],x.prototype,"said",2);C([b({attribute:!1})],x.prototype,"credentials",2);C([c()],x.prototype,"repo",2);C([c()],x.prototype,"one",2);C([c()],x.prototype,"options",2);C([c()],x.prototype,"processes",2);C([c()],x.prototype,"machines",2);C([c()],x.prototype,"helper",2);C([c()],x.prototype,"events",2);C([c()],x.prototype,"errors",2);C([ue("psm-access-dialog")],x.prototype,"editor",2);C([c()],x.prototype,"claim",2);C([ue("psm-code")],x.prototype,"code",2);x=C([y("psm-extension-view")],x);const Ut=e=>e.asking.length?0:Ii[e.state];var Ri=Object.defineProperty,Hi=Object.getOwnPropertyDescriptor,Q=(e,t,s,i)=>{for(var a=i>1?void 0:i?Hi(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&Ri(t,s,a),a};let W=class extends ae{constructor(){super(...arguments),this.permission="see",this.all=[],this.repos=[],this.events=[],this.search="",this.wanted="any",this.wide="any"}async load(){[this.options,this.all,this.repos,this.events]=await Promise.all([this.options??p.access(),p.permissions(),p.repos.list(),p.history().catch(()=>[])])}rows(e){return this.all.filter(t=>t.category!=="theme").map(t=>({one:t,entry:t.permissions.find(s=>s.id===e)}))}free(e){return e.how==="none"}render(){if(!this.options)return r`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;const e=se(this.options.permissions,this.permission);return r`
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
    `}renderChoice(e,t){const s=this.rows(e),i=s.filter(n=>n.one.how==="enforced"&&n.entry.asking.length).length,a=s.filter(n=>this.free(n.one)||n.entry.state==="allowed").length;return r`<button
      aria-current=${e===this.permission?"true":"false"}
      @click=${()=>this.permission=e}
    >
      <span>${t}</span>
      <span class="row" style="gap:4px; flex-wrap:nowrap">
        ${i?r`<span class="pill ask" title="${i} asking">${i}</span>`:l}
        <span class="pill plain" title="${a} have it">${a}</span>
      </span>
    </button>`}renderFilters(){const e=(t,s,i)=>r`<option value=${s} ?selected=${t===s}>${i}</option>`;return r`<div class="row" style="margin-top:12px">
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
    </div>`}fits({one:e,entry:t}){const s=[e.name,e.slug,...t.items.map(n=>n.text),...t.asking.map(it)];if(this.search&&!s.join(" ").toLowerCase().includes(this.search.toLowerCase()))return!1;const i=this.free(e),a=i||t.wide;return this.wide==="wide"&&!a||this.wide==="list"&&(a||!t.items.length)?!1:this.wanted==="any"?!0:this.wanted==="asking"?e.how==="enforced"&&t.asking.length>0:this.wanted===(i?"allowed":t.state)}renderRows(e){const t=this.rows(e).filter(n=>this.fits(n)),s=n=>this.free(n.one),i=n=>!s(n)&&n.one.how==="enforced"&&n.entry.asking.length>0,a=[["No limits",s],["Asking",i],["Allowed",n=>!s(n)&&!i(n)&&n.entry.state==="allowed"],["Denied",n=>!s(n)&&!i(n)&&n.entry.state==="denied"],["Never asked",n=>!s(n)&&!i(n)&&n.entry.state==="never"]];return t.length?a.map(([n,o])=>{const d=t.filter(o);return d.length?r`<section class="card group">
        <header><h2 class="grow">${n}</h2><span class="hint">${d.length}</span></header>
        ${d.map(h=>this.renderRow(h,e))}
      </section>`:l}):r`<div class="card"><div class="empty">Nothing fits this search.</div></div>`}renderRow({one:e,entry:t},s){const i=this.free(e),a=t.asking.slice(0,4).map(it).join("; ");return r`<div class="perm">
      <div>
        <button class="link" @click=${()=>this.go({page:"extension",id:e.id})}><b>${e.name}</b></button>
        <p class="hint" style="overflow-wrap:anywhere">
          ${i?e.category==="plugin"?"A card, so it can do what whoever looks at it can":"Runs inside Home Assistant, so it can do this without being asked":t.asking.length&&e.how==="enforced"?`Wants: ${a}`:t.items.length?t.items.map(pt).join(", "):e.slug}
        </p>
      </div>
      <div class="act">
        ${_e(i?"none":t.how)} ${i?r`<span class="pill wild">Everything</span>`:Xt(t)}
        ${i?r`<span class="pill bad">Cannot be denied</span>`:t.asking.length&&e.how==="enforced"&&t.state!=="allowed"?r`<span class="pill ask">Asking</span>`:Qt(t)}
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
    </details>`:l}async edit(e,t){const s=se(this.options.permissions,t),i=["entities","names"].includes(s.kind)?await p.choices().catch(()=>{}):void 0,a=await this.editor.open({info:s,who:e.name,own:e.domains,access:this.repos.find(o=>o.id===e.id)?.access??null,options:this.options,choices:i});if(!a)return;const n=e.permissions.find(o=>o.id===t).asking.map(o=>o.name);await this.act(e.id,async()=>{const{note:o}=await p.repos.setAccess(e.id,a);return n.length&&await p.repos.refuse(e.id,n),o},o=>o?`Saved, but ${o}`:`Saved, and ${e.name} has started again with that`)}};W.styles=[A,S,me,R`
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
    `];Q([b()],W.prototype,"permission",2);Q([c()],W.prototype,"all",2);Q([c()],W.prototype,"repos",2);Q([c()],W.prototype,"options",2);Q([c()],W.prototype,"events",2);Q([c()],W.prototype,"search",2);Q([c()],W.prototype,"wanted",2);Q([c()],W.prototype,"wide",2);Q([ue("psm-access-dialog")],W.prototype,"editor",2);W=Q([y("psm-permissions-view")],W);var Ni=Object.defineProperty,Di=Object.getOwnPropertyDescriptor,V=(e,t,s,i)=>{for(var a=i>1?void 0:i?Di(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&Ni(t,s,a),a};const Mi=[["","detect automatically"],["integration","integration"],["plugin","Lovelace card"],["theme","theme"],["python_script","python script"],["appdaemon","AppDaemon app"],["addon","Home Assistant add-on"]];let M=class extends ae{constructor(){super(...arguments),this.credentials=[],this.items=[],this.all=[],this.adding=!1,this.hacs=[],this.hacsName="HACS",this.errors={},this.loaded=!1}async load(){this.items=await p.repos.list(),this.loaded=!0,await Promise.all([p.helper.status().then(e=>this.helper=e),p.usage.about().then(e=>this.uses=e,()=>{}),p.errors.about().then(e=>this.errors=e,()=>{}),p.permissions().then(e=>this.all=e),p.hacs.list().then(e=>{this.hacs=e.repositories.filter(t=>t.supported&&!t.ours),this.hacsName=e.name??"HACS"})])}render(){const e=this.items.filter(o=>o.update_available&&!o.changes_nothing).length,t=this.items.filter(o=>o.own&&o.update_available&&!o.pinned),s=this.items.filter(o=>o.last_checked).sort((o,d)=>o.last_checked<d.last_checked?1:-1)[0],i=this.all.filter(Oe).length,a=this.all.filter(o=>this.isFree(o)).length,n=[`${this.items.length} here`,e?`${e} with an update`:"",i?`${i} asking for something`:"",a?`${a} without limits`:""];return r`
      ${this.renderSaid()} ${this.renderUntried()}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Extensions</h2>
            <p class="hint" style="margin:0">${n.filter(Boolean).join(", ")}</p>
          </div>
          ${t.length>1?r`<button ?disabled=${this.busy!==""} @click=${()=>this.updateMine(t)}>
                Update my ${t.length}
              </button>`:l}
          <span class="hint">${s?as(s):""}</span>
          <button ?disabled=${this.busy!==""} @click=${this.checkAll}>
            ${this.busy==="all"?"Checking…":"Check for updates"}
          </button>
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add extension"}
          </button>
        </div>
      </div>

      ${this.adding?this.renderAdd():l} ${this.renderWhose()}
      ${this.items.length===0&&!this.adding&&this.loaded?r`<div class="card"><div class="empty">Nothing here yet.</div></div>`:[...this.items].sort((o,d)=>this.weight(d)-this.weight(o)).map(o=>this.renderRow(o))}
      <psm-usage-table .uses=${this.uses} @open-usage=${o=>this.openUsage(o.detail)}></psm-usage-table>
      ${this.hacs.length?this.renderHacs():l}
    `}openUsage(e){const t=this.all.find(s=>s.domains.includes(e))?.id;t&&this.go({page:"extension",id:t,tab:"usage"})}isFree(e){return e?.how==="none"&&!e.own&&["integration","plugin","python_script","appdaemon"].includes(e.category)}weight(e){const t=this.all.find(s=>s.id===e.id);return(t?Oe(t)*10:0)+(e.update_available?5:0)+(this.isFree(t)?1:0)}renderRow(e){const t=this.all.find(a=>a.id===e.id),s=t?Oe(t):0,i=(t?.flags??[]).filter(a=>["sign-in","psm","obfuscated"].includes(a.name)&&(!t.own||a.places.some(n=>n.package)));return r`<div class="row ext"><button class="ext" @click=${()=>this.go({page:"extension",id:e.id})}>
      <span class="grow" style="flex-basis:320px">
        <b>${t?.name??e.name}</b>
        <span class="hint" style="margin-left:6px">
          ${de(e,e.installed_ref,e.installed_version)}${e.update_available?r` → ${de(e,e.available_ref,e.available_version)}`:l}
        </span><br />
        <span class="hint">${t?ts(t):e.installed?e.slug:`${e.slug}, not installed`}</span>
        ${e.last_error?r`<br /><span style="color:var(--psm-bad); font-size:13px">${e.last_error}</span>`:l}
      </span>
      ${this.isFree(t)?r`<span class="pill bad">
            ${t.category==="plugin"?"No limits: a card":"No limits: runs inside Home Assistant"}
          </span>`:l}
      ${i.length?r`<span class="pill warn" title=${i.map(a=>a.means).join(". ")}>Suspicious code</span>`:l}
      ${t?.domains.some(a=>this.errors[a])?r`<span class="pill warn">New errors</span>`:l}
      ${t?.domains.some(a=>this.uses?.extensions[a]?.unusual.length)?r`<span class="pill warn">Uses more than usual</span>`:l}
      ${s?r`<span class="pill ask">${s} to decide</span>`:l}
      ${e.own?r`<span class="pill plain">Yours</span>`:l}
      ${ds(e)}
      ${e.held_back?r`<span class="pill ${e.held_back.stands_out?.length?"warn":"plain"}">
            ${os(e,e.held_back.sha,e.held_back.version)} held back${e.held_back.stands_out?.length?", something stands out":""}
          </span>`:l}
      ${e.category==="addon"?r`<span class="pill plain">Add-on</span>`:l}
    </button>
    <div class="does">${this.renderDoes(e)}</div></div>`}renderDoes(e){const t=()=>this.go({page:"review",id:e.id,ref:e.available_ref??void 0});return this.busy===e.id?r`<div style="width:240px; max-width:100%">
        ${Ie(this.reading??{doing:"Getting its code",done:0,of:0,what:"packages"})}
      </div>`:e.installed?e.update_available?e.changes_nothing?r`<span class="hint" title=${is}>Nothing here changes</span>
        <button class="small" ?disabled=${this.busy!==""} @click=${e.own?()=>this.updateNow(e):t}>
          ${e.own?"Update":"Review update"}
        </button>`:e.own?r`<button class="small primary" ?disabled=${this.busy!==""} @click=${()=>this.updateNow(e)}>Update</button>`:r`<button class="small" @click=${t}>Review update</button>`:r`<span class="hint">Up to date</span>`:e.own?r`<button class="small primary" ?disabled=${this.busy!==""} @click=${()=>this.updateNow(e)}>Install</button>`:r`<button class="small" @click=${t}>Review and install</button>`}renderWhose(){const e=this.items.filter(s=>s.own===null&&s.credential_id);if(!e.length)return l;const t=s=>this.act("whose",async()=>{const i=[];for(const a of e){const{note:n}=await p.repos.setOwn(a.id,s);n&&i.push(`${a.name}: ${n}`)}return i},i=>i.join(". ")||(s?"They update with one click from now on, and nothing is asked.":"They stay as they are."));return r`<div class="card">
      <h3>${e.length===1?"Is this your own extension?":"Are these your own extensions?"}</h3>
      <p>${e.map(s=>s.name).join(", ")}</p>
      <p class="hint">
        ${es}
      </p>
      <div class="actions">
        <button ?disabled=${this.busy!==""} @click=${()=>t(!1)}>No</button>
        <button class="primary" ?disabled=${this.busy!==""} @click=${()=>t(!0)}>
          ${this.busy==="whose"?"Working…":e.length===1?"Yes, it is mine":"Yes, they are mine"}
        </button>
      </div>
    </div>`}async updateMine(e){for(const t of e)if(await this.updateNow(t),this.error)return;this.notice=`Updated ${e.map(t=>t.name).join(", ")}`}renderUntried(){const e=this.helper?.untried,t=this.items.filter(s=>s.isolation_active).length;return!e||!t?l:r`<div class="banner warn">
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
                ${Mi.map(([e,t])=>r`<option value=${e}>${t}</option>`)}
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
          <label class="inline" style="margin-bottom:6px">
            <input type="checkbox" name="own" />
            It is my own: its updates install with one click, and it may do everything
          </label>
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
        <h3>Installed by ${this.hacsName.replace(/^The/,"the")}</h3>
        <p class="hint">
          Taking one over changes nothing about it: the same files at the same version stay where
          they are. From then on its updates come from here, with everything that goes with that,
          and ${this.hacsName.replace(/^The/,"the")} lets go of it.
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
    `}onAdd(e){e.preventDefault();const t=new FormData(e.target),s={url:String(t.get("url")??"").trim(),credential_id:String(t.get("credential_id")??"")||null,category:String(t.get("category")??"")||null,ref_kind:String(t.get("ref_kind")??"tag"),pinned_ref:String(t.get("pinned_ref")??"").trim()||null,auto_update:t.get("auto_update")==="on",own:t.get("own")==="on"?!0:null};this.act("add",async()=>{const{id:i,own:a}=await p.repos.add(s);this.adding=!1,a||this.go({page:"review",id:i})},"Added")}takeOver(e){this.act("hacs",async()=>{const t=[];for(const s of e)try{const{modified:i,note:a}=await p.hacs.takeOver(s.id);i.length&&t.push(`${s.full_name} has files that were changed by hand, and the next update replaces them: ${i.join(", ")}`),a&&t.push(a)}catch(i){t.push(`${s.full_name}: ${je(i)}`)}return t},t=>t.join(". ")||`Took over ${e.map(s=>s.full_name).join(", ")}`)}checkAll(){this.act("all",()=>p.updates.check(),e=>{const t=e.held_back?.length??0;return`Checked ${e.checked}, ${e.updates.length} with updates${t?`, ${t} held back by minimum age`:""}${e.reading?.length?`, ${e.reading.length} being read by an AI before they are installed`:""}${Object.keys(e.asking??{}).length?`, ${Object.keys(e.asking??{}).length} asking for more`:""}${e.skipped_locked?`, ${e.skipped_locked} skipped while locked`:""}`})}};M.styles=[A,S,me,R`
      .row.ext {
        margin-bottom: 8px;
        padding: 0 18px 0 0;
        border: 1px solid var(--psm-line);
        border-radius: var(--psm-radius);
        background: var(--psm-card);
        flex-wrap: nowrap;
      }
      button.ext {
        display: flex;
        flex: 1;
        flex-wrap: wrap;
        gap: 8px 14px;
        align-items: center;
        min-width: 0;
        padding: 13px 0 13px 18px;
        border: 0;
        background: none;
        text-align: left;
        font-size: 14px;
      }
      .does {
        flex: none;
        text-align: right;
      }
      @media (max-width: 560px) {
        .row.ext {
          flex-wrap: wrap;
          padding: 0;
        }
        .does {
          flex: 1 1 100%;
          padding: 0 18px 13px;
          text-align: left;
        }
      }
    `];V([b({attribute:!1})],M.prototype,"credentials",2);V([c()],M.prototype,"items",2);V([c()],M.prototype,"all",2);V([c()],M.prototype,"adding",2);V([c()],M.prototype,"hacs",2);V([c()],M.prototype,"hacsName",2);V([c()],M.prototype,"helper",2);V([c()],M.prototype,"uses",2);V([c()],M.prototype,"errors",2);V([c()],M.prototype,"loaded",2);M=V([y("psm-repos-view")],M);var ji=Object.defineProperty,Li=Object.getOwnPropertyDescriptor,O=(e,t,s,i)=>{for(var a=i>1?void 0:i?Li(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&ji(t,s,a),a};let E=class extends ae{constructor(){super(...arguments),this.rid="",this.ai=[],this.inside=!1,this.said="",this.choice={},this.draft=te(null),this.sure=!1}async load(){if(this.repo=(await p.repos.list()).find(e=>e.id===this.rid),!this.repo)return this.go({page:"list"},!0);this.options??=await p.access(),this.helper=await p.helper.status(),!this.review&&(this.review=await p.repos.review(this.rid,this.ref,e=>this.reading=e),this.draft=te(this.repo.access))}connectedCallback(){super.connectedCallback(),this.addEventListener("show-code",e=>{this.show(e.detail)}),this.addEventListener("ask-somebody",e=>{this.askSomebody(e.detail)})}show(e){return this.code.show(this.rid,e,this.review?.sha)}askSomebody(e){return this.code.ask(this.rid,this.review?.sha,e)}get held(){return this.repo?.category==="integration"&&!!this.helper?.isolates&&this.repo.isolated&&!this.inside}groups(){const e=[];for(const t of this.review?.decisions??[]){const s=e.find(i=>i.id===t.id);s?s.asks.push(t):e.push({id:t.id,asks:[t]})}return e}render(){const{repo:e,review:t,options:s}=this,i=r`<p style="margin:0 0 10px">
      <button class="link" @click=${()=>this.leave()}>‹ Back</button>
    </p>`;if(!e||!t||!s)return r`${i}${this.renderSaid()}
        ${this.error?l:r`<div class="card">
              <p>Reading its code, without running any of it. This is done once for each version.</p>
              ${Ie(this.reading??{doing:"Getting its code",done:0,of:0,what:"packages"})}
            </div>`}`;const a=this.held?this.groups():[],n=a.filter(g=>!this.choice[g.id]).length,o=a.filter(g=>this.choice[g.id]==="deny").length,d=e.installed_ref===t.sha,h={follows:e.follows,names:t.names},u=e.held_back?.sha===t.sha?e.held_back.eligible_at:null,f=d?this.inside?"Run it inside":"Move it":e.installed?"Update":"Install";return r`
      ${i} ${this.renderSaid()}
      ${this.said?r`<div class="banner warn">${this.said}</div>`:l}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>
              ${t.early?"Held back:":d?this.inside?"Run inside Home Assistant:":"A process of its own:":f}
              ${e.name}
            </h2>
            <p class="hint" style="margin:0">
              ${e.slug} ·
              ${t.installed?r`${de(h,e.installed_ref,t.installed)} → `:l}${de(h,t.sha,t.version)}
            </p>
          </div>
          <button @click=${()=>this.askSomebody()}>Copy the whole report for an AI</button>
        </div>
        ${t.early?r`<p style="margin:10px 0 0">
              The minimum release age holds it back until ${u?K(u):"it is old enough"}. This is what
              was found in it so far. It is read once more before it is installed, for a package that it brings
              along may have been withdrawn by then.
            </p>`:this.held?r`<p style="margin:10px 0 0">
              ${e.own?"It is your own, so there is nothing to decide.":a.length?e.access?`${a.length===1?"One thing is new and needs":`${a.length} things are new and need`} a decision. The rest stays as you have it.`:"It gets a process of its own. It always has its own entities, and has nothing else until you allow it.":e.access?"It wants nothing that you have not decided on already.":"Nothing in its code points to anything that would have to be allowed."}
            </p>`:l}
      </div>
      ${this.held||t.early?l:this.renderNoLimits(e,t)}
      ${this.held&&t.changes.length?this.renderChanges(t):l}
      ${this.held&&t.inside.length?r`<div class="banner warn">
            It uses something that only works inside Home Assistant (${t.inside.map(g=>g.name).join(", ")}).
            In a process of its own some of it will not work.
          </div>`:l}
      ${a.length?r`<section class="card group">
            <header><h2>${t.early?"What there will be to decide":"To decide"}</h2></header>
            ${a.map(g=>this.renderGroup(g))}
          </section>`:l}
      ${this.renderFlags(t)}
      ${this.needsTrust(e)?r`<psm-ai
            .rid=${this.rid}
            .ref=${this.ref}
            @ai-said=${g=>this.ai=g.detail}
          ></psm-ai>`:l}
      ${this.renderWhatElse(t)} ${this.renderRights(t)}
      ${t.early?l:r`<div class="card">
        <div class="row">
          <p class="grow hint" style="margin:0">
            ${n?`${n} still to decide.`:o?`${o} denied. Some of it may not work, and you can change that at any time.`:a.length?"All decided.":l}
          </p>
          <button ?disabled=${this.busy!==""} @click=${()=>this.leave()}>Not now</button>
          <button
            class="primary"
            ?disabled=${this.busy!==""||n>0||!this.held&&this.needsTrust(e)&&!this.sure&&!e.own}
            @click=${()=>this.install(e)}
          >
            ${this.busy?"Working…":f}
          </button>
        </div>
      </div>`}
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `}leave(){this.go(this.repo?.installed?{page:"extension",id:this.rid}:{page:"list"},!0)}needsTrust(e){return["integration","plugin","python_script","appdaemon"].includes(e.category)}renderNoLimits(e,t){if(!this.needsTrust(e)||e.own)return l;const s=e.category==="plugin",i=e.category==="integration"&&!this.helper?.isolates;return r`<div class="danger-box">
      <h3>Nothing will limit ${s?"this card":"this extension"}</h3>
      <p>
        ${s?"It runs in the browser of whoever looks at it, and can do everything that they can: see and control all entities, change settings, and change the permissions here.":"It will run inside Home Assistant. It can read every password, control everything and run commands."}
        ${i?r`<br />To run it in a process of its own takes the current helper. Install or update that on the
              Settings tab first.`:l}
        ${t.flags.length?"Look at what stands out in its code below.":"What was read from its code is below."}
      </p>
      <label class="inline" style="margin:12px 0 0">
        <input type="checkbox" @change=${a=>this.sure=a.target.checked} />
        I trust it as much as Home Assistant itself
      </label>
    </div>`}renderChanges(e){return r`<div class="banner warn">
      It changes ${e.changes.map(t=>t.name).join(", ")} while it runs, which Home Assistant may use as
      well. In a process of its own it changes only its own copy. If it is there to guard or to alter Home
      Assistant, <b>it does nothing there</b>, even if it says that it is running.
      ${e.early?l:r`<div class="actions">
            <button @click=${()=>this.inside=!0}>Run it inside Home Assistant, without any limits…</button>
          </div>`}
    </div>`}renderGroup(e){const t=se(this.options.permissions,e.id),s=this.choice[e.id],i=t.kind==="entities",a=e.asks.some(o=>"network"in o.allowed_by||"permission"in o.allowed_by)&&!!t.kind,n=this.chosenText(e.id);return r`<div class="perm">
      <div>
        <h3>${t.name}</h3>
        <p class="hint">${t.what}</p>
        ${e.asks.map(o=>r`<div style="margin-top:4px">
            ${o.opens}${o.what&&o.what!==o.opens?r` <span class="hint">${o.what}</span>`:l}
            ${ct(o.places,d=>{this.show(d)})}
          </div>`)}
        ${t.warns?r`<div class="note">${t.warns}</div>`:l}
        ${ns(this.ai,e.id,e.asks.flatMap(o=>o.places??[]),o=>{this.show(o)})}
        ${s==="chosen"||s==="allow"?r`<p style="margin-top:6px"><span class="pill ${a&&s==="allow"?"wild":"list"}">${n}</span></p>`:l}
      </div>
      <div class="act">
        ${_e("guessed")}
        <button class="small" @click=${()=>this.askSomebody(`want:${e.asks[0].name}`)}>Copy for an AI</button>
        ${this.review.early?l:r`<span class="seg" role="group" aria-label=${t.name}>
          <button aria-pressed=${s==="deny"?"true":"false"} @click=${()=>this.deny(e)}>Deny</button>
          ${i||e.asks.some(o=>o.allowed_by.secret==="*")?l:r`<button
                aria-pressed=${s==="allow"?"true":"false"}
                @click=${()=>this.allow(e)}
              >
                ${a?"Allow all":e.asks.length===1?"Allow":"Allow these"}
              </button>`}
          ${t.kind?r`<button aria-pressed=${s==="chosen"?"true":"false"} @click=${()=>this.choose(e)}>
                Choose…
              </button>`:l}
        </span>`}
      </div>
    </div>`}chosenText(e){const t=this.draft;if(e==="see"||e==="control"){const i=t[e],a=[i.ha==="all"?"all of Home Assistant's":"",i.ext==="all"?"all of other extensions'":""],n=i.rules.map(([o,d,h])=>pt({text:h,by:d,never:o==="deny"}));return[...a,...n].filter(Boolean).join(", ")||"only its own"}return e==="internet"||e==="lan"?t.network[e]==="all"?"Everything":t.network.hosts.join(", ")||"nothing":t.permissions.includes(e)?"Allowed":{scripts:t.shares.starts,mqtt:t.shares.topics,native:t.shares.native,loads:t.shares.loads,secrets:[...t.shares.secrets,...t.shares.storage],others:t.shares.integrations,unreviewed:[...t.shares.actions,...t.shares.calls],files:t.shares.files.map(i=>`${i.path} (${i.write?"change":"read"})`),devices:t.devices.map(i=>this.options.devices[i]??i)}[e]?.join(", ")||"nothing"}set(e,t){this.choice={...this.choice,[e]:t}}deny(e){this.draft=Ui(this.draft,te(this.repo.access),e),this.set(e.id,"deny")}async allow(e){const t=se(this.options.permissions,e.id);if(t.group==="all"&&!t.kind)return this.choose(e);this.draft=at(this.draft,e.asks),this.set(e.id,"allow")}async choose(e){const t=se(this.options.permissions,e.id),s=["entities","names"].includes(t.kind)?await p.choices().catch(()=>{}):void 0,i=at(this.draft,e.asks.filter(n=>!Object.values(n.allowed_by).includes("*"))),a=await this.editor.open({info:t,who:this.repo.name,own:[],access:this.choice[e.id]==="chosen"?this.draft:i,options:this.options,choices:s});a&&(this.draft=te(a),this.set(e.id,this.chosenText(e.id)==="nothing"||this.chosenText(e.id)==="only its own"?"deny":"chosen"))}renderFlags(e){const t=e.changed?.flags??[],s=e.changed?t:e.flags,i=e.changed?e.flags.length:0;return!s.length&&!i?l:r`<section class="card group">
      <header><h2>What stands out in its code</h2></header>
      <p class="hint" style="margin:0 0 6px">
        ${e.changed?s.length?"This is new in this version.":"Nothing new stands out in this version.":"This is about what no permission can hold. Most of it can be harmless."}
      </p>
      <psm-flags .flags=${s} .fresh=${!!e.changed}></psm-flags>
    </section>`}renderWhatElse(e){const t=e.changed,s=e.changed_files,i=e.packages,a=i.filter(o=>o.problem),n=t?[...t.packages.map(o=>o.from?o.to?`Python package ${o.name} ${o.from} is now ${o.to}`:`No longer needs ${o.name}`:`New Python package ${o.name} ${o.to??""}`),...t.gone.map(o=>`No longer: ${o}`)]:[];return r`
      ${n.length||s.length?r`<section class="card">
            <h2 style="font-size:16px">What else changed</h2>
            <ul style="margin:6px 0 0; padding-left:20px">${n.map(o=>r`<li>${o}</li>`)}</ul>
            ${s.length?r`<details style="margin-top:8px">
                  <summary>${s.length===1?"1 file":`${s.length} files`} changed</summary>
                  ${s.map(o=>r`<div class="mono hint">${o.how} ${o.path}</div>`)}
                </details>`:l}
          </section>`:l}
      ${!t&&i.length?r`<details class="card">
            <summary><b>Python packages that come along: ${i.length}</b></summary>
            ${i.map(o=>r`<div class="part">
                ${o.name} ${o.version??"(any version)"}
                <span class="hint">
                  ${o.there?"Home Assistant has it already;":""}
                  ${o.by?.length?`for ${o.by.join(", ")};`:""} ${o.uploaded?`uploaded ${new Date(o.uploaded).toLocaleDateString()}`:""} ${o.problem??""}
                </span>
              </div>`)}
          </details>`:l}
      ${a.length?r`<div class="banner warn">
            ${a.map(o=>o.name).join(", ")} could not be read, so there may be more to it.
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
      ${e.rights.map(t=>r`<div class="perm"><div>${t.name}</div><div class="act">${_e("declared")}</div></div>`)}
    </section>`:l}async install(e){this.busy=e.id,this.error="";try{const t=this.held?this.draft:void 0;this.inside&&e.isolated&&await p.repos.patch(e.id,{isolated:!1});const s=await p.repos.install(e.id,this.ref,t);this.go({page:"extension",id:e.id,notice:ut(e,s)},!0)}catch(t){this.error=je(t),t instanceof v&&t.code==="AsksForMore"&&(this.review=void 0,this.choice={},await this.begin())}finally{this.busy=""}}};O([b()],E.prototype,"rid",2);O([b()],E.prototype,"ref",2);O([c()],E.prototype,"ai",2);O([b({type:Boolean})],E.prototype,"inside",2);O([b()],E.prototype,"said",2);O([c()],E.prototype,"repo",2);O([c()],E.prototype,"review",2);O([c()],E.prototype,"options",2);O([c()],E.prototype,"helper",2);O([c()],E.prototype,"choice",2);O([c()],E.prototype,"draft",2);O([c()],E.prototype,"sure",2);O([ue("psm-access-dialog")],E.prototype,"editor",2);O([ue("psm-code")],E.prototype,"code",2);E=O([y("psm-review-view")],E);function Ui(e,t,s){const i=te(e),{id:a,asks:n}=s,o=(d,h,u)=>[...d.filter(f=>!u(f)),...h.filter(u)];if(i.permissions=o(i.permissions,t.permissions,d=>d===a),(a==="see"||a==="control")&&(i[a]=structuredClone(t[a])),a==="devices"&&(i.devices=[...t.devices]),a==="internet"||a==="lan"){const d=n.map(h=>h.allowed_by.host);i.network[a]=t.network[a],i.network.hosts=o(i.network.hosts,t.network.hosts,h=>d.includes(h))}a==="files"&&(i.shares.files=structuredClone(t.shares.files));for(const{allowed_by:d}of n)for(const[h,u]of Object.entries(ss))d[h]&&(i.shares[u]=[...t.shares[u]]);return i}var Wi=Object.defineProperty,Fi=Object.getOwnPropertyDescriptor,G=(e,t,s,i)=>{for(var a=i>1?void 0:i?Fi(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&Wi(t,s,a),a};let j=class extends w{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.scanned=[],this.scannedHost="",this.removing=""}connectedCallback(){super.connectedCallback(),this.loadHelper(),this.loadCertificates(),this.loadMachines()}async loadMachines(){try{this.machines=await p.machines.list()}catch{this.machines=void 0}}async loadCertificates(){try{this.certificates=await p.certificates.list()}catch{this.certificates=void 0}}async loadHelper(){try{this.helper=await p.helper.status()}catch{this.helper=void 0}}render(){return r`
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
    `}onPair(e){e.preventDefault();const t=e.target,s=new FormData(t),i=a=>String(s.get(a)??"").trim();this.run(async()=>{const a=i("name");this.machines=await p.machines.pair({name:a,address:i("address"),port:Number(i("port")),code:i("code")}),this.notice=`${a} is paired. Choose it in the details of an integration.`,t.reset()})}onForget(e){this.run(async()=>{this.machines=await p.machines.forget(e.name),this.notice=`Removed ${e.name}`})}certificate(e){const t=new Date(e.not_after),s=t.getTime()-Date.now()<60*864e5;return r`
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
    `}onCertificate(e){e.preventDefault();const t=e.target,s=String(new FormData(t).get("pem")??"");this.run(async()=>{const i=new Set(this.certificates?.map(n=>n.fingerprint));this.certificates=await p.certificates.add(s);const a=this.certificates.filter(n=>!i.has(n.fingerprint));this.notice=a.length?`Added ${a.map(n=>n.title).join(", ")}`:"That one was here already",t.reset()})}onRemoveCertificate(e){this.run(async()=>{this.certificates=await p.certificates.remove(e.fingerprint),this.removing="",this.notice=`Removed ${e.title}. Home Assistant stops trusting it at its next start.`})}async run(e){this.busy=!0,this.error="",this.notice="";try{await e()}catch(t){this.error=t instanceof v?t.message:String(t)}finally{this.busy=!1}}onScan(e){e.preventDefault();const t=new FormData(e.target),s=String(t.get("host")??"").trim(),i=Number(t.get("port")??22);this.run(async()=>{const a=await p.hosts.scan(s,i);this.scanned=a.keys,this.scannedHost=`${a.host}:${a.port}`})}onTrust(){this.run(async()=>{const e=await p.hosts.trust(this.scanned.map(t=>t.line));this.notice=`Added ${e.added} host ${e.added===1?"key":"keys"}`,this.scanned=[]})}helperText(){const e=this.helper;if(!e)return"Checking…";switch(e.state){case"active":return`Active (helper ${e.running_version}).`;case"restart_needed":return"Installed. Restart Home Assistant once to start it.";case"outdated":return`Active (helper ${e.running_version}); version ${e.bundled_version} is available.`;case"ready":return`Active (helper ${e.running_version}); version ${e.bundled_version} starts with Home Assistant's next restart.`;default:return"Not installed: integrations run inside Home Assistant, and their updates need a restart."}}renderHelperNews(){const e=this.helper;if(!e)return l;const t=e.review&&!e.review.known?e.review:null;return r`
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
    `}onInstallHelper(){this.run(async()=>{this.helper=await p.helper.install(),this.notice="Helper installed. Restart Home Assistant once to start it."})}onRestart(){this.run(async()=>{await p.core.restart(),this.notice="Restart requested. Home Assistant will be unreachable for a moment."})}};j.styles=[A,S];G([b({attribute:!1})],j.prototype,"info",2);G([c()],j.prototype,"busy",2);G([c()],j.prototype,"error",2);G([c()],j.prototype,"notice",2);G([c()],j.prototype,"scanned",2);G([c()],j.prototype,"scannedHost",2);G([c()],j.prototype,"helper",2);G([c()],j.prototype,"certificates",2);G([c()],j.prototype,"removing",2);G([c()],j.prototype,"machines",2);j=G([y("psm-settings-view")],j);var zi=Object.defineProperty,Bi=Object.getOwnPropertyDescriptor,Te=(e,t,s,i)=>{for(var a=i>1?void 0:i?Bi(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&zi(t,s,a),a};let pe=class extends w{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.mode="none"}render(){return r`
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
    `}renderConfigured(){const{unlocked:e,retry_after:t,failed_attempts:s,kdf_n:i}=this.status;return r`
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
          <dd>scrypt, cost ${i??"unknown"}</dd>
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
    `}async run(e,t){this.busy=!0,this.error="",this.notice="";try{const s=await e();this.notice=t,this.mode="none",this.dispatchEvent(new CustomEvent("vault-changed",{detail:s,bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof v?s.message:String(s),this.dispatchEvent(new CustomEvent("vault-refresh",{bubbles:!0,composed:!0}))}finally{this.busy=!1}}onCreate(e){e.preventDefault();const t=e.target,s=new FormData(t),i=String(s.get("passphrase")??"");if(i!==String(s.get("confirm")??"")){this.error="The two passphrases do not match";return}this.run(()=>p.vault.setPassphrase(i),"Passphrase set, vault unlocked")}onUnlock(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>p.vault.unlock(String(t.get("passphrase")??"")),"Vault unlocked")}onLock(){this.run(()=>p.vault.lock(),"Vault locked")}onChange(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>p.vault.change(String(t.get("current")??""),String(t.get("next")??"")),"Passphrase changed")}onRemove(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>p.vault.remove(String(t.get("passphrase")??"")),"Passphrase removed")}};pe.styles=[A,S];Te([b({attribute:!1})],pe.prototype,"status",2);Te([c()],pe.prototype,"busy",2);Te([c()],pe.prototype,"error",2);Te([c()],pe.prototype,"notice",2);Te([c()],pe.prototype,"mode",2);pe=Te([y("psm-vault-view")],pe);var qi=Object.defineProperty,Vi=Object.getOwnPropertyDescriptor,Y=(e,t,s,i)=>{for(var a=i>1?void 0:i?Vi(t,s):t,n=e.length-1,o;n>=0;n--)(o=e[n])&&(a=(i?o(t,s,a):o(a))||a);return i&&a&&qi(t,s,a),a};const cs=[["repos","Extensions"],["permissions","Permissions"],["ahead","Home Assistant"],["credentials","Credentials"],["vault","Vault"],["settings","Settings"]];function Wt({tab:e,at:t}){return`#${(t?.page==="extension"?["extension",t.id,t.tab??"permissions"]:t?.page==="review"?["review",t.id,t.ref??"",t.inside?"inside":""]:[e]).map(encodeURIComponent).join("/")}`}function Ft(e){let t=[];try{t=e.replace(/^#/,"").split("/").map(decodeURIComponent)}catch{}const[s,i,a,n]=t;if(s==="extension"&&i){const o=["permissions","source","usage"].find(d=>d===a);return{tab:"repos",at:{page:s,id:i,tab:o}}}return s==="review"&&i?{tab:"repos",at:{page:s,id:i,ref:a||void 0,inside:n==="inside"}}:{tab:cs.find(([o])=>o===s)?.[0]??"repos"}}const Gi=R`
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
`;let L=class extends w{constructor(){super(...arguments),this.tab="repos",this.credentials=[],this.fatal="",this.trouble="",this.away=!1,this.renewal=""}connectedCallback(){super.connectedCallback(),this.bootstrap(),window.addEventListener("psm-away",e=>this.away=e.detail),this.addEventListener("vault-changed",e=>{this.status=e.detail,this.loadCredentials()}),this.addEventListener("go",e=>{const{replace:t,...s}=e.detail;this.move({tab:s.page==="permissions"?"permissions":"repos",at:s.page==="extension"||s.page==="review"?s:void 0},t)}),history.scrollRestoration="manual",this.show(Ft(location.hash)),window.addEventListener("popstate",e=>{this.show(Ft(location.hash)),this.scrollBack(Number(e.state?.y)||0)}),this.addEventListener("vault-refresh",()=>{this.loadStatus()}),this.addEventListener("credentials-changed",()=>{this.loadCredentials(),this.loadStatus()})}get address(){return Wt({tab:this.tab,at:this.at})}show({tab:e,at:t}){this.tab=e,this.at=t}move(e,t=!1){const[s,i]=[this.address,Wt(e)],a=location.pathname+location.search+i;t||i===s?history.replaceState(null,"",a):(history.replaceState({y:window.scrollY},""),history.pushState(null,"",a));const n=e.at?.page==="extension"&&this.at?.page==="extension"&&e.at.id===this.at.id;this.show(e),n||window.scrollTo(0,0)}async scrollBack(e){const t=location.hash;window.scrollTo(0,0);for(let s=0;e&&s<40&&location.hash===t&&window.scrollY<1;s++)(document.documentElement.scrollHeight-window.innerHeight>=e||s===39)&&window.scrollTo(0,e),await new Promise(i=>setTimeout(i,50))}render(){if(this.fatal)return r`<div class="page"><div class="banner bad">${this.fatal}</div></div>`;if(!this.status)return r`<div class="page"><div class="empty">
        ${this.away?"Home Assistant does not answer at the moment. It may be starting…":"Loading…"}
      </div></div>`;const e=this.status.passphrase_set&&!this.status.unlocked;return r`
      <div class="page">
        <h1>Private Sources</h1>
        <nav>
          ${cs.map(([t,s])=>r`
              <button class="tab ${this.tab===t?"active":""}" @click=${()=>this.move({tab:t})}>
                ${s}
                ${t==="vault"&&this.status?.passphrase_set?r`<span class="dot ${this.status.unlocked?"ok":"warn"}"></span>`:l}
                ${t==="credentials"&&this.wantsRecovery()?r`<span class="dot warn"></span>`:l}
              </button>
            `)}
        </nav>

        ${e&&this.tab!=="vault"?r`<div class="banner warn">
              The vault is locked. Protected repositories cannot be reached until you unlock it on
              the Vault tab.
            </div>`:l}

        ${this.away&&this.renewal!=="restarting"?r`<div class="banner warn" role="status">
              Home Assistant does not answer at the moment. It may be starting. This page goes on by itself
              as soon as it does.
            </div>`:l}
        ${this.renderHelper()}
        <main>${this.renderTab()}</main>
      </div>
    `}renderHelper(){const{state:e,bundled_version:t}=this.helper??{};if(this.renewal==="restarting")return r`<div class="banner ok">Home Assistant is restarting. This page works again in a minute.</div>`;if(this.renewal==="later"||!["outdated","restart_needed","ready"].includes(e??""))return l;const s={outdated:`The helper in Home Assistant is an older one. Version ${t} needs one restart.`,restart_needed:"The new helper is installed. Restart Home Assistant to start it. Until then, integrations in processes of their own cannot be started anew.",ready:`Version ${t} of the helper is ready, and starts with the next restart of Home Assistant.`}[e];return r`${this.trouble?r`<div class="banner bad">${this.trouble}</div>`:l}
    <div class="banner ${e==="ready"?"ok":"warn"} row">
      <span class="grow">${this.renewal==="asking"?"Restart Home Assistant now? Nothing in the house can be controlled for a minute.":s}</span>
      <button @click=${()=>this.renewal=this.renewal?"":"later"}>${this.renewal?"Cancel":"Later"}</button>
      <button class="primary" @click=${this.onRenew}>
        ${this.renewal?"Restart":e==="outdated"?"Update and restart":"Restart"}
      </button>
    </div>`}async onRenew(){if(!this.renewal){this.renewal="asking";return}this.renewal="restarting",this.trouble="";try{this.helper?.state==="outdated"&&await p.helper.install(),await p.core.restart()}catch(e){this.trouble=e instanceof v?e.message:String(e),this.renewal="",await this.loadHelper();return}for(;this.renewal==="restarting";)await new Promise(e=>setTimeout(e,5e3)),await this.loadHelper(),this.helper?.state==="active"&&(this.renewal="")}async loadHelper(){try{this.helper=await p.helper.status()}catch{}}renderTab(){const e=this.status;switch(this.tab){case"vault":return r`<psm-vault-view .status=${e}></psm-vault-view>`;case"credentials":return r`<psm-credentials-view .status=${e}></psm-credentials-view>`;case"permissions":return r`<psm-permissions-view></psm-permissions-view>`;case"ahead":return r`<psm-ahead-view></psm-ahead-view>`;case"settings":return r`<psm-settings-view .info=${this.info}></psm-settings-view>`;default:return this.renderExtensions()}}renderExtensions(){const e=this.at;return e?.page==="extension"?St(e.id,r`<psm-extension-view
          .rid=${e.id}
          .tab=${e.tab??"permissions"}
          .said=${e.notice??""}
          .credentials=${this.credentials}
        ></psm-extension-view>`):e?.page==="review"?St(this.address,r`<psm-review-view .rid=${e.id} .ref=${e.ref} .inside=${e.inside??!1} .said=${e.notice??""}></psm-review-view>`):r`<psm-repos-view .credentials=${this.credentials}></psm-repos-view>`}async bootstrap(){this.applyTheme();try{const[e,t]=await Promise.all([p.info(),p.vault.status()]);this.info=e,this.status=t,this.loadHelper(),await this.loadCredentials()}catch(e){this.fatal=e instanceof v?e.message:String(e)}}async applyTheme(){const e=window.matchMedia("(prefers-color-scheme: dark)").matches;try{const t=await p.theme(e),s=document.documentElement;for(const[i,a]of Object.entries(t.variables))s.style.setProperty(`--${i}`,a)}catch{}}wantsRecovery(){const e=this.status;return e.lost>0||!e.recovery_made_at&&this.credentials.some(t=>t.tier==="unattended")}async loadStatus(){try{this.status=await p.vault.status()}catch{}}async loadCredentials(){try{this.credentials=await p.credentials.list()}catch{this.credentials=[]}}};L.styles=[A,S,Gi];Y([c()],L.prototype,"tab",2);Y([c()],L.prototype,"at",2);Y([c()],L.prototype,"status",2);Y([c()],L.prototype,"info",2);Y([c()],L.prototype,"credentials",2);Y([c()],L.prototype,"fatal",2);Y([c()],L.prototype,"helper",2);Y([c()],L.prototype,"trouble",2);Y([c()],L.prototype,"away",2);Y([c()],L.prototype,"renewal",2);L=Y([y("psm-app")],L);
