let totalNumbersPrinted = 0;

for (let row = 1; row <= 5; row++) {
  let rowString = "";
  
  for (let col = 1; col <= row; col++) {
    rowString += col + (col === row ? "" : " ");
    totalNumbersPrinted++;
  }
  
  console.log(rowString);
}

console.log(`Total Numbers Printed: ${totalNumbersPrinted}`);