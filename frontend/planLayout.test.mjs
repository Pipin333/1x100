import {test} from "node:test";
import assert from "node:assert/strict";
import { groupLabels } from "./src/lib/planRooms.ts";

test("does not join two room names separated by PDF.js synthetic spacing", () => {
  const item = (str,x,width,height=14)=>({str,transform:[14,0,0,14,x,381],width,height,hasEOL:false});
  const items = [item("Baño",335,33),item(" ",368,4,0),item("principal",372,60),
    item(" ",432,119,0),item("Cocina",551,47)];
  assert.deepEqual(groupLabels(items,1),[{text:"Baño principal",page:1},{text:"Cocina",page:1}]);
});
