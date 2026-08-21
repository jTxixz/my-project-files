let totalSum = 0;
let totalCount = 0;

for (let i = 1; i <= 100; i++) {
  if (i % 2 !== 0 && i % 7 !== 0) {
    totalSum += i;
    totalCount++;
  }
}

console.log(`Total Sum: ${totalSum}`);
console.log(`Total Count: ${totalCount}`);