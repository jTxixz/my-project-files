// let nodeJsDevCount = 0;

// for (let i = 1; i <= 30; i++) {
//   if (i % 3 === 0 && i % 5 === 0) {
//     console.log("NodeJS Dev");
//     nodeJsDevCount++;
//   } else if (i % 3 === 0) {
//     console.log("Node");
//   } else if (i % 5 === 0) {
//     console.log("JS");
//   } else {
//     console.log(i);
//   }
// }

// console.log(`Total 'NodeJS Dev' Printed: ${nodeJsDevCount}`);

let express = require('express');
let app = express();
app.listen(3000, () => {
  console.log('Server is running on port 3000');
});