/* focus.js — optional "Focus" filter (currently: Gender).
   A focus tag is a lens that cuts across themes: one item can be in "Connectivity & telecoms" AND tagged "Gender".
   TO REMOVE: delete the <script src="focus.js"></script> line at the bottom of index.html. Nothing else depends on this file.
   TO EDIT:   change the FOCUS list below. Matching runs in the browser on title + summary + keywords. */
(function () {
  const FOCUS = [
    { name: 'Gender', pattern: /\b(gender(ed)?|women|woman|girls?|female|feminis[mt]s?)\b/i },
    // To add another lens later, e.g.:  { name: 'Youth', pattern: /\b(youth|young people|adolescents?)\b/i },
  ];
  const cache = new WeakMap();
  function values(a) {
    let v = cache.get(a);
    if (!v) {
      const text = [a.title, a.desc, a.notes, ...(Array.isArray(a.keywords) ? a.keywords : [])].join(' ');
      v = FOCUS.filter(f => f.pattern.test(text)).map(f => f.name);
      cache.set(a, v);
    }
    return v;
  }
  if (window.DB) window.DB.register({ key: 'focus', label: 'Focus', values, order: FOCUS.map(f => f.name) });
})();
