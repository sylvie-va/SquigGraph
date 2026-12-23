// Preference bounds; load + setup + per-DF re-composition.

var prefBoundsObj; // Preference Bounds Phone object

// load preference bounds files
function loadPrefBounds(boundsName, callback, onMissing) {
    let lpf = pf => d3.text(preference_bounds_dir+pf+".txt").catch(()=>null);
    let f = LR.map(s =>lpf(boundsName+" "+s))
    Promise.all(f).then(function (frs) {
        if (!frs.some(f=>f!==null)) {
            alert("Bounds not found!");
            if (onMissing) onMissing();
        } else {
            let ch = frs.map(f => f && Equalizer.interp(f_values, tsvParse(f)));
            ch = ch.filter(c => c !== null); // Remove null elements
            callback(ch);
        }
    });
}

function createPrefBounds(ch) {
    prefBoundsObj = { isPrefBounds:true, phone:"Preference Bounds",
    fullName:"Preference Bounds", dispName:"Preference Bounds",
    fileName:"Preference Bounds", rawChannels:ch, preComp:ch, id:-70 };
    smoothPhone(prefBoundsObj);
    normalizePhone(prefBoundsObj);
    prefBoundsObj.offset=prefBoundsObj.offset||0;
    prepPrefBounds(); // the target may have been displayed before the bounds loaded
}

function setPrefBounds(ch) {
    createPrefBounds(ch);

    if (preference_bounds_startup) {
        if (activePhones.filter(p => p.phone == "Preference Bounds").length !== 0) removePhone(activePhones.filter(p => p.phone == "Preference Bounds")[0]);
        doc.select("#cusdf-bounds").classed("selected", true);
        activePhones.push(prefBoundsObj);
        prefBoundsObj.active = true;
        setCurves(prefBoundsObj, undefined, prefBoundsObj.lr);
        updatePaths();
    }
}

// create preference bounds phone object
loadPrefBounds(preference_bounds_name, setPrefBounds);

// Dropdown to choose between the bounds of different rigs
function addPrefBoundsSelect() {
    let sets = typeof preference_bounds_sets !== "undefined" ? preference_bounds_sets : [];
    if (sets.length < 2) return;
    let shownName = preference_bounds_name;
    let select = doc.select("#cusdf-bounds-rig").style("display", null);
    select.selectAll("option").data(sets).join("option")
        .attr("value", s => s.name).text(s => s.rig);
    select.property("value", shownName);
    select.on("change", function () {
        let name = this.value;
        loadPrefBounds(name, function (ch) {
            if (select.property("value") !== name) return; // changed again while loading
            shownName = name;
            let old = prefBoundsObj;
            createPrefBounds(ch);
            let i = activePhones.indexOf(old);
            if (i === -1) return; // bounds are switched off
            old.active = false;
            prefBoundsObj.active = true;
            activePhones[i] = prefBoundsObj;
            setCurves(prefBoundsObj, undefined, prefBoundsObj.lr);
            updatePaths();
        }, function () {
            if (select.property("value") === name) select.property("value", shownName);
        });
    });
}
addPrefBoundsSelect();

// multiply/add pref bounds by base target
function prepPrefBounds() {
    if (!prefBoundsObj || !df || !df.rawChannels) return;
    let ch = [...prefBoundsObj.preComp]; // copy the original channels
    let base = df.rawChannels[0].map(d => d[1]);
    for (let i=0; i<ch.length; i++) {
        ch[i] = ch[i].map((d, j) => [d[0], d[1] + base[Math.min(j, base.length-1)]]);
    }
    prefBoundsObj.rawChannels = prefBoundsObj.channels = prefBoundsObj.lr = ch;
    normalizePhone(prefBoundsObj);
    prefBoundsObj.smooth = null;
    smoothPhone(prefBoundsObj);
}
