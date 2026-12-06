
/** @OnlyCurrentDoc */
function populateExpenseTemplate() {
  const p = {"headers": ["ID", "Description", "Amount", "Date", "Category", "Notes"], "categories": ["Office Supplies", "Travel & Transport", "Technology", "Professional Services", "Facilities", "Marketing & Sales", "Team & HR", "Finance & Admin"], "rows": [[1, "Office supplies purchase", 234.5, 45306, "Office Supplies", "Staples order"], [2, "Client lunch meeting", 87.23, 45307, "Marketing & Sales", "With Acme Corp"], [3, "Software subscription", 49.99, 45308, "Technology", "Monthly Slack"], [4, "Travel - taxi", 32.0, 45309, "Travel & Transport", "Airport pickup"], [5, "Equipment repair", 175.0, 45310, "Facilities", "Printer maintenance"], [6, "Team building event", 450.0, 45311, "Team & HR", "Bowling night"], [7, "Marketing materials", 312.75, 45313, "Marketing & Sales", "Brochure printing"], [8, "Utilities payment", 189.34, 45314, "Facilities", "Electric bill"], [9, "Professional development", 299.0, 45315, "Team & HR", "Online course"], [10, "Office snacks", 67.89, 45316, "Office Supplies", "Weekly supplies"], [11, "Client gift basket", 125.0, 45317, "Marketing & Sales", "Thank you gift"], [12, "Shipping costs", 45.67, 45320, "Travel & Transport", "FedEx"], [13, "Web hosting", 19.99, 45321, "Technology", "Monthly fee"], [14, "Phone bill", 134.56, 45322, "Finance & Admin", "Company phones"], [15, "Cleaning service", 200.0, 45323, "Professional Services", "Monthly service"], [16, "Insurance premium", 567.0, 45324, "Professional Services", "Quarterly payment"], [17, "Bank fees", 25.0, 45327, "Finance & Admin", "Wire transfer"], [18, "Legal consultation", 350.0, 45328, "Professional Services", "Contract review"], [19, "Hardware purchase", 899.99, 45329, "Technology", "New laptop"], [20, "Parking fees", 45.0, 45330, "Travel & Transport", "Monthly pass"], [21, "Conference registration", 275.0, 45331, "Team & HR", "Tech summit"], [22, "Catering", 189.5, 45334, "Team & HR", "Team lunch"], [23, "Domain renewal", 14.99, 45335, "Technology", "Annual fee"], [24, "Office rent", 2500.0, 45336, "Facilities", "Monthly rent"], [25, "Advertising", 450.0, 45337, "Marketing & Sales", "Google ads"]], "dates": ["2024-01-15", "2024-01-16", "2024-01-17", "2024-01-18", "2024-01-19", "2024-01-20", "2024-01-22", "2024-01-23", "2024-01-24", "2024-01-25", "2024-01-26", "2024-01-29", "2024-01-30", "2024-01-31", "2024-02-01", "2024-02-02", "2024-02-05", "2024-02-06", "2024-02-07", "2024-02-08", "2024-02-09", "2024-02-12", "2024-02-13", "2024-02-14", "2024-02-15"], "reviews": [[6, "Review: matches Technology and Facilities. Printer maintenance is a repair rather than a purchase."], [8, "Review: matches Office Supplies and Marketing & Sales. The brochures are for marketing."], [21, "Review: matches Travel & Transport and Finance & Admin. The charge is for parking."]], "audit": [["Source reconciliation", "Review needed"], ["CSV at delivery", 7739.4], ["Brief benchmark", 7439.41], ["CSV minus benchmark", 299.99]], "summary": [{"r": 2, "label": "Total Amount", "f": "=SUM(C:C)", "value": 7739.4}, {"r": 3, "label": "Record Count", "f": "=COUNT(A:A)", "value": 25.0}, {"r": 5, "label": "Office Supplies Total", "f": "=SUMIF(E:E,\"Office Supplies\",C:C)", "value": 302.39}, {"r": 6, "label": "Travel Total", "f": "=SUMIF(E:E,\"Travel & Transport\",C:C)", "value": 122.67}, {"r": 7, "label": "Technology Total", "f": "=SUMIF(E:E,\"Technology\",C:C)", "value": 984.96}], "countNote": "COUNT excludes the text header. =COUNT(A:A)-1 would report 24, not the 25 numeric IDs present.", "recon": "CSV total 7,739.40; brief total 7,439.41; source minus brief +299.99. Source amounts retained. Please confirm the benchmark or supply corrected source entries."};
  const lock = LockService.getDocumentLock();
  if (!lock.tryLock(5000)) throw Error('Another update is in progress.');
  try {
    const sh = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
    if (!same(sh.getRange('A1:F1').getValues()[0], p.headers))
      throw Error('Select the template tab with the specified ID through Notes headers.');
    if (sh.getMaxColumns() < 8 || sh.getMaxRows() < p.rows.length + 1)
      throw Error('The template needs at least eight columns and room for the data rows.');

    // Do not mix records with an existing register or overwrite summary content.
    const height = Math.max(sh.getLastRow(), p.rows.length + 1, 12);
    if (sh.getMaxRows() < height) throw Error('Insufficient template rows.');
    const area = sh.getRange(1,1,height,8);
    if (!area.canEdit() || area.isPartOfMerge())
      throw Error('Use an editable, unmerged template copy.');
    const old = area.getValues(), formulas = area.getFormulas(), notes = area.getNotes();
    const summary = new Map(p.summary.map(x => [x.r,x]));
    for (let i=0; i<height; ++i) {
      for (let j=0; j<8; ++j) {
        if (i===0 && j<6) continue;
        if (old[i][j]==='' && !formulas[i][j] && !notes[i][j]) continue;
        if (notes[i][j]) throw Error('Use a blank template copy; existing notes found.');
        if (i===0 && !formulas[i][j] && old[i][j]===['Summary','Value'][j-6]) continue;
        const s=summary.get(i+1);
        if (s && j===6 && !formulas[i][j] && old[i][j]===s.label) continue;
        if (s && j===7 && (formulas[i][j]===s.f ||
            (s.r===3 && formulas[i][j]==='=COUNT(A:A)-1'))) continue;
        throw Error('Existing content at row '+(i+1)+', column '+(j+1)+
                    '. Nothing written. Use an empty template copy.');
      }
    }
    const n=p.rows.length;
    const range=sh.getRange(2,1,n,6);
    range.setValues(p.rows);
    sh.getRange(2,3,n,1).setNumberFormat('#,##0.00');
    sh.getRange(2,4,n,1).setNumberFormat('yyyy-mm-dd');
    sh.getRange(2,5,n,1).setDataValidation(SpreadsheetApp.newDataValidation()
      .requireValueInList(p.categories,true).setAllowInvalid(false).build());
    p.reviews.forEach(([r,note])=>sh.getRange(r,5).setNote(note).setBackground('#fff1ca'));
    sh.getRange('G1:H1').setValues([['Summary','Value']]);
    sh.getRange('A1:H1').setBackground('#204458').setFontColor('white').setFontWeight('bold');
    p.summary.forEach(s=>{
      sh.getRange(s.r,7).setValue(s.label);
      sh.getRange(s.r,8).setFormula(s.f).setNumberFormat(s.r===3?'0':'#,##0.00');
    });
    sh.getRange('H2').setNote(p.recon);
    sh.getRange('H3').setNote(p.countNote);
    sh.getRange('G9:H12').setValues(p.audit);
    sh.getRange('H10:H12').setNumberFormat('#,##0.00');
    sh.getRange('G9:H9').setBackground('#fff1ca').setFontWeight('bold');
    [65,210,110,115,185,210,175,140].forEach((w,i)=>sh.setColumnWidth(i+1,w));
    sh.setFrozenRows(1);
    SpreadsheetApp.flush();
    const dates=sh.getRange(2,4,n,1).getDisplayValues();
    range.getValues().forEach((row,i)=>row.forEach((v,j)=>{
      if (j===3 ? dates[i][0]!==p.dates[i] : v!==p.rows[i][j])
        throw Error('Readback mismatch at row '+(i+2)+', column '+(j+1));
    }));
    p.summary.forEach(s=>{
      const cell=sh.getRange(s.r,8), v=cell.getValue();
      if (cell.getFormula()!==s.f || typeof v!=='number' || Math.abs(v-s.value)>0.000001)
        throw Error('Formula check failed at '+cell.getA1Notation());
    });
    console.log('Verified native register: '+sh.getParent().getUrl()+'#gid='+sh.getSheetId());
  } finally { lock.releaseLock(); }
}
