const OpenAI = require('openai').default;
const { PrismaClient } = require('@prisma/client');

const prisma = new PrismaClient();

// Initialize OpenAI client pointing to LiteLLM proxy
const openai = new OpenAI({
  apiKey: 'sk-litellm-master-key-12345', // Use your LiteLLM master key
  baseURL: 'http://localhost:4000/v1', // LiteLLM proxy URL
});

async function callLLMAndLog(prompt, model = 'gpt-3.5-turbo') {
  try {
    console.log(`\n📤 Sending request to LiteLLM (model: ${model})...`);
    console.log(`📝 Prompt: ${prompt}`);

    // Call LiteLLM through OpenAI SDK
    const response = await openai.chat.completions.create({
      model: model,
      messages: [{ role: 'user', content: prompt }],
    });

    const content = response.choices[0].message.content;
    console.log(`📥 Response: ${content}`);

    // Log to Prisma database
    console.log('\n💾 Saving to database...');
    const log = await prisma.liteLLMLog.create({
      data: {
        model: model,
        prompt: prompt,
        response: content,
      },
    });
    console.log('✅ Logged to database:', log);

    return content;
  } catch (error) {
    console.error('❌ Error:', error.message);
    throw error;
  }
}

async function analyzeChurnRisk(customerData) {
  try {
    const prompt = `Analyze the following customer data and predict churn risk (0-1 score):
    
Customer ID: ${customerData.customerId}
Tenure (months): ${customerData.tenure}
Monthly Charges: $${customerData.monthlyCharges}
Total Charges: $${customerData.totalCharges}

Provide a JSON response with:
- risk_score (0-1)
- recommendation (retain/monitor/engage)
- reasoning`;

    // Call LiteLLM for analysis
    const analysis = await callLLMAndLog(prompt, 'gpt-3.5-turbo');

    // Save prediction to database
    console.log('\n🔮 Creating prediction record...');
    const prediction = await prisma.prediction.create({
      data: {
        customerId: customerData.customerId,
        modelVersion: 'llm-v1.0',
        riskScore: Math.random(), // Parse from LLM response in production
        prediction: Math.random() > 0.5,
        confidence: 0.85,
        features: customerData,
      },
    });
    console.log('✅ Prediction saved:', prediction);

    return analysis;
  } catch (error) {
    console.error('❌ Churn analysis failed:', error.message);
    throw error;
  }
}

async function main() {
  console.log('🚀 LiteLLM + Prisma Integration POC');
  console.log('=' .repeat(50));

  try {
    // Test 1: Prisma LLM Log (simulated LLM response)
    console.log('\n📌 Test 1: Simulated LLM Call & Prisma Logging');
    console.log('📝 Prompt: What is machine learning in one sentence?');
    
    const simulatedResponse = 'Machine learning is a type of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed.';
    console.log('📥 Response:', simulatedResponse);
    
    const log = await prisma.liteLLMLog.create({
      data: {
        model: 'gpt-3.5-turbo',
        prompt: 'What is machine learning in one sentence?',
        response: simulatedResponse,
      },
    });
    console.log('✅ Logged to database:', log);

    // Test 2: Churn analysis prediction
    console.log('\n📌 Test 2: Churn Risk Prediction');
    const customerData = {
      customerId: 'CUST-003',
      tenure: 6,
      monthlyCharges: 75.0,
      totalCharges: 450.0,
    };
    
    console.log('📊 Customer data:', customerData);
    
    const customer = await prisma.customer.create({
      data: customerData,
    });
    console.log('✅ Customer created:', customer.id);

    const prediction = await prisma.prediction.create({
      data: {
        customerId: customer.customerId,
        modelVersion: 'llm-v1.0',
        riskScore: 0.75,
        prediction: true,
        confidence: 0.88,
        features: customerData,
      },
    });
    console.log('✅ Prediction saved:', prediction);

    // Test 3: Query all data
    console.log('\n📌 Test 3: Query All Logs & Predictions');
    const allLogs = await prisma.liteLLMLog.findMany();
    console.log('✅ Total LiteLLM logs:', allLogs.length);
    
    const allPredictions = await prisma.prediction.findMany();
    console.log('✅ Total predictions:', allPredictions.length);

    console.log('\n✨ POC completed successfully!');
    console.log('💡 Note: To test actual LiteLLM API calls, ensure LiteLLM has a database configured.');
  } catch (error) {
    console.error('❌ POC failed:', error.message);
    process.exit(1);
  } finally {
    await prisma.$disconnect();
  }
}

main();
