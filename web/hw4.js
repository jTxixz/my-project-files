const target = 300;
let currentBalance = 0;
let weekNumber = 1;

while (currentBalance < target) {
  let deposit = 25;
  
  if (weekNumber % 2 === 0) {
    deposit += 15;
  }
  
  currentBalance += deposit;
  
  console.log(`Week ${weekNumber}: Deposited $${deposit}, Total Balance: $${currentBalance}`);
  weekNumber++;
}

console.log("Target Reached");
console.log(`Total weeks taken: ${weekNumber - 1}`);
console.log(`Final balance: $${currentBalance}`);