//variables to hold the values
let totalSum = 0;
let totalCount = 0;

//loop through numbers from 1 to 100 inclusive
for (let i = 1; i <= 100; i++) {
    //condition: check if the number is odd AND not divisible by 7
    if (i % 2 !== 0 && i % 7 !== 0) {
        totalSum += i;       //add the matching number to the sum
        totalCount++;        //increment our counter
    }
}

//print the final calculated results to the terminal console
console.log(`Total Sum: ${totalSum}`);
console.log(`Total Count: ${totalCount}`);

/*
answer to first exercise 1:
    node index.js                                                                                 ─╯
    Total Sum: 2157
    Total Count: 43
*/

