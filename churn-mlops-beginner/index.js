const { PrismaClient } = require('@prisma/client');
const prisma = new PrismaClient();

async function main() {
  console.log('🚀 Starting Prisma examples...\n');

  // Example 1: Log an LLM call
  console.log('📝 Creating LiteLLM log...');
  const log = await prisma.liteLLMLog.create({
    data: {
      model: 'gpt-3.5-turbo',
      prompt: 'Hello world',
      response: 'Hi there!',
    },
  });
  console.log('✅ Created log:', log);

  // Example 2: Query logs
  console.log('\n📚 Querying all LiteLLM logs...');
  const logs = await prisma.liteLLMLog.findMany();
  console.log('✅ Found logs:', logs);

  // Example 3: Create an experiment
  console.log('\n🧪 Creating experiment...');
  const experiment = await prisma.experiment.create({
    data: {
      name: 'Churn Prediction v1',
      accuracy: 0.85,
    },
  });
  console.log('✅ Created experiment:', experiment);

  // Example 4: Create a customer
  console.log('\n👤 Creating customer...');
  const customer = await prisma.customer.create({
    data: {
      customerId: 'CUST-001',
      tenure: 12,
      monthlyCharges: 65.5,
      totalCharges: 786.0,
    },
  });
  console.log('✅ Created customer:', customer);

  // Example 5: Create a prediction
  console.log('\n🔮 Creating prediction...');
  const prediction = await prisma.prediction.create({
    data: {
      customerId: customer.customerId,
      modelVersion: 'v1.0',
      riskScore: 0.72,
      prediction: true,
      confidence: 0.88,
    },
  });
  console.log('✅ Created prediction:', prediction);

  // Example 6: Query customer with predictions
  console.log('\n📊 Querying customer with predictions...');
  const customerWithPredictions = await prisma.customer.findUnique({
    where: { customerId: 'CUST-001' },
    include: { predictions: true },
  });
  console.log('✅ Customer with predictions:', customerWithPredictions);

  console.log('\n✨ All examples completed!');
}

main()
  .catch(e => {
    console.error('❌ Error:', e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
