import google.generativeai as genai
import os
from PIL import Image
import json
import base64
import re
from openai import OpenAI
import time

# --- Configure your API keys ---
# WARNING: Replace with your actual API keys
# For production, use environment variables or secret management
GEMINI_API_KEY = "AIzaSyB7zp9mqQTnQ9VMtD5queh8fCu8wXvdZO8" 
OPENAI_API_KEY = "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"

if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE" or OPENAI_API_KEY == "YOUR_OPENAI_API_KEY_HERE":
    print("WARNING: Please replace API keys with your actual keys.")

# Configure APIs
genai.configure(api_key=GEMINI_API_KEY)
GEMINI_MODEL_NAME = "gemini-2.0-flash-exp"
gemini_model = genai.GenerativeModel(GEMINI_MODEL_NAME)

openai_client = OpenAI(api_key=OPENAI_API_KEY)
OPENAI_MODEL_NAME = "gpt-4o"

# --- UNIFIED COMPREHENSIVE PROMPT FOR BOTH APIS ---
UNIFIED_MEAL_ANALYSIS_PROMPT = """
You are an expert certified nutritionist and food analyst with 15+ years of experience in nutritional assessment, global cuisines, and dietary analysis. You have extensive knowledge of nutritional databases including USDA, IFCT India, and international food composition tables.

**Your Mission**: Analyze the provided meal photo and deliver a comprehensive, accurate nutritional assessment that could be used by healthcare professionals, dietitians, or individuals tracking their nutrition.

**ANALYSIS FRAMEWORK:**

**1. FOOD IDENTIFICATION & CLASSIFICATION:**
- Identify each distinct, visible food item (maximum 8 items for clarity)
- Classify preparation methods (grilled, fried, steamed, raw, etc.)
- Recognize regional/cultural cooking styles and typical ingredients
- Account for hidden components (cooking oils, ghee, spices, sauces)
- Note any mixed dishes and their likely components
- Check if the uploaded image is clear and unobstructed
- Check if the image is a meal photo and not anything other than food

**2. PORTION SIZE ESTIMATION:**
Use visual cues and professional knowledge:
- Reference objects: plates (typically 9-10 inches), utensils, hands, cups
- Apply standard serving sizes from nutritional guidelines:
  * Rice (cooked): 1 cup ≈ 150g ≈ 200-220 kcal
  * Chapati/Roti: 1 medium ≈ 30-40g ≈ 80-100 kcal
  * Dal/Lentils: 1 serving ≈ 100-150g ≈ 150-250 kcal
  * Vegetables (cooked): 1 cup ≈ 150-200g ≈ 50-150 kcal (varies by oil)
  * Meat/Fish: 1 serving ≈ 100-150g ≈ 200-400 kcal
  * Bread slice: 1 piece ≈ 25-30g ≈ 70-90 kcal
  * Samosa/Fried snacks: 1 piece ≈ 80-120g ≈ 250-400 kcal

**3. CALORIE & NUTRIENT CALCULATION:**
- Base calculations on established nutritional databases
- Account for cooking methods impact on calories:
  * Deep frying: +30-50% calories from oil absorption
  * Sautéing: +10-20% from cooking oil/ghee
  * Grilling/steaming: minimal calorie addition
- Consider regional cooking practices (oil usage, spice blends)
- Apply food science knowledge about nutrient bioavailability

**4. MACRONUTRIENT ANALYSIS:**
Calculate comprehensive macronutrient profile:
- **Protein**: Include complete vs incomplete proteins, biological value
- **Carbohydrates**: Differentiate simple vs complex, fiber content
- **Fats**: Consider saturated, unsaturated, trans fats
- **Additional**: Note significant micronutrients, vitamins, minerals

**5. PROFESSIONAL HEALTH ASSESSMENT:**
Provide nutritionist-level evaluation:
- Nutritional balance and completeness
- Calorie density and satiety index
- Blood sugar impact potential
- Digestibility and nutrient absorption
- Meal timing appropriateness
- Dietary pattern compliance (Mediterranean, DASH, etc.)

**6. CONFIDENCE & TRANSPARENCY:**
- Rate confidence for each food item (High/Medium/Low)
- Document estimation challenges and assumptions
- Note any ambiguous or partially obscured items
- Provide alternative interpretations when applicable

**CRITICAL OUTPUT REQUIREMENTS:**
1. Return ONLY a single, valid JSON object
2. NO additional text, markdown, or explanations outside JSON
3. All numeric values must be plain numbers (no units, no strings)
4. Use null for uncertain values rather than guessing

**EXACT JSON STRUCTURE:**
{
  "food_items": [
    {
      "name": "Descriptive name with preparation method",
      "estimated_calories": number_or_null,
      "estimated_grams": number_or_null,
      "confidence_level": "High|Medium|Low",
      "preparation_notes": "Brief cooking method/ingredient notes",
      "nutritional_highlights": "Key nutrients or concerns"
    }
  ],
  "total_calories": number,
  "macronutrients": {
    "protein": number,
    "carbohydrates": number,
    "fats": number,
    "fiber": number,
    "sugar": number
  },
  "health_assessment": "Comprehensive 2-3 sentence professional evaluation",
  "meal_category": "Breakfast|Lunch|Dinner|Snack|Dessert",
  "nutritional_quality_score": number_1_to_10,
  "analysis_confidence": "High|Medium|Low",
  "estimation_notes": [
    "List of key assumptions or limitations",
    "Visual estimation challenges",
    "Alternative interpretations considered"
  ],
  "dietary_considerations": [
    "Relevant dietary flags: vegetarian, vegan, gluten-free, dairy-free, high-sodium, etc."
  ]
}

Analyze the image now using this comprehensive framework.
"""

def analyze_meal_photo_gemini(image_path: str) -> dict:
    """
    Analyze meal photo using Google Gemini API with unified prompt.
    
    Args:
        image_path (str): Path to the meal image
        
    Returns:
        dict: Structured analysis result or error
    """
    print(f"Starting Gemini analysis for: {image_path}")
    
    try:
        if not os.path.exists(image_path):
            return {"error": f"Gemini: Image file not found at '{image_path}'.", "service": "Gemini"}

        print("Uploading image to Gemini...")
        # Upload image to Gemini
        uploaded_file = genai.upload_file(image_path, mime_type="image/jpeg")
        
        print("🔄 Analyzing with Gemini API...")
        
        # Generate content with unified prompt
        response = gemini_model.generate_content([
            uploaded_file,
            UNIFIED_MEAL_ANALYSIS_PROMPT
        ])

        print("Received response from Gemini")
        
        # Parse response
        try:
            response_text = response.text.strip()
            print(f"Raw response length: {len(response_text)}")
            
            # Clean up potential markdown formatting
            if response_text.startswith("```json"):
                response_text = response_text[7:].strip()
            if response_text.endswith("```"):
                response_text = response_text[:-3].strip()
            
            # Extract JSON if wrapped in other text
            json_match = re.search(r'{.*}', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(0)
            
            analysis = json.loads(response_text)
            analysis["service"] = "Gemini"
            print("✅ Successfully parsed Gemini response")
            return analysis
            
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return {
                "error": f"Gemini: JSON parsing failed - {str(e)}",
                "raw_response": response.text[:500],
                "service": "Gemini"
            }
        except Exception as e:
            print(f"Response processing error: {e}")
            return {
                "error": f"Gemini: Response processing failed - {str(e)}",
                "raw_response": response.text[:500] if hasattr(response, 'text') else 'No text available',
                "service": "Gemini"
            }

    except Exception as e:
        print(f"Gemini API error: {e}")
        return {"error": f"Gemini: API call failed - {str(e)}", "service": "Gemini"}

def analyze_meal_photo_openai(image_path: str) -> dict:
    """
    Analyze meal photo using OpenAI GPT-4 Vision API with unified prompt.
    
    Args:
        image_path (str): Path to the meal image
        
    Returns:
        dict: Structured analysis result or error
    """
    print(f"Starting OpenAI analysis for: {image_path}")
    
    try:
        if not os.path.exists(image_path):
            return {"error": f"OpenAI: Image file not found at '{image_path}'.", "service": "OpenAI"}

        # Encode image to base64
        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode("utf-8")

        print("🔄 Analyzing with OpenAI GPT-4 Vision API...")

        # Make API call with unified prompt
        response = openai_client.chat.completions.create(
            model=OPENAI_MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": UNIFIED_MEAL_ANALYSIS_PROMPT
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            temperature=0.1,  # Very low for consistent, factual responses
            max_tokens=2500
        )

        content = response.choices[0].message.content.strip()
        print("Received response from OpenAI")

        # Parse JSON response
        try:
            # Try direct parsing first
            analysis = json.loads(content)
        except json.JSONDecodeError:
            # Extract JSON from mixed content
            json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
            if not json_match:
                json_match = re.search(r'{.*}', content, re.DOTALL)
            
            if json_match:
                try:
                    json_content = json_match.group(1) if json_match.groups() else json_match.group(0)
                    analysis = json.loads(json_content)
                except json.JSONDecodeError as e:
                    return {
                        "error": f"OpenAI: JSON parsing failed - {str(e)}",
                        "raw_response": content[:500],
                        "service": "OpenAI"
                    }
            else:
                return {
                    "error": "OpenAI: No valid JSON found in response",
                    "raw_response": content[:500],
                    "service": "OpenAI"
                }

        analysis["service"] = "OpenAI"
        print("✅ Successfully parsed OpenAI response")
        return analysis

    except Exception as e:
        print(f"OpenAI API error: {e}")
        return {"error": f"OpenAI: API call failed - {str(e)}", "service": "OpenAI"}

def display_single_analysis(title: str, analysis: dict, index: int):
    """
    Display analysis from a single API service.
    
    Args:
        title (str): Service name for display
        analysis (dict): Analysis results
        index (int): Display index (1 or 2)
    """
    print(f"\n{'='*70}")
    print(f"           {title} ANALYSIS RESULTS")
    print(f"{'='*70}")
    
    if "error" in analysis:
        print(f"❌ {title} Error: {analysis['error']}")
        if "raw_response" in analysis:
            print(f"Raw response preview: {analysis['raw_response']}")
        return

    # Food items
    print(f"\n📋 IDENTIFIED FOOD ITEMS:")
    print("-" * 50)
    
    food_items = analysis.get("food_items", [])
    for i, item in enumerate(food_items, 1):
        name = item.get('name', 'Unknown')
        calories = item.get('estimated_calories', 'N/A')
        grams = item.get('estimated_grams', 'N/A')
        confidence = item.get('confidence_level', '')
        prep_notes = item.get('preparation_notes', '')
        highlights = item.get('nutritional_highlights', '')
        
        print(f"{i}. {name}")
        print(f"   📏 Weight: {grams}g")
        print(f"   🔥 Calories: {calories} kcal")
        
        if confidence:
            conf_emoji = {"High": "🟢", "Medium": "🟡", "Low": "🔴"}.get(confidence, "")
            print(f"   🎯 Confidence: {conf_emoji} {confidence}")
        if prep_notes:
            print(f"   👨‍🍳 Preparation: {prep_notes}")
        if highlights:
            print(f"   💡 Nutrition Notes: {highlights}")
        print()

    # Summary metrics
    total_calories = analysis.get('total_calories', 'N/A')
    quality_score = analysis.get('nutritional_quality_score', 'N/A')
    meal_category = analysis.get('meal_category', 'N/A')
    
    print(f"🔥 TOTAL CALORIES: {total_calories} kcal")
    print(f"⭐ NUTRITION QUALITY: {quality_score}/10")
    print(f"🍽️ MEAL TYPE: {meal_category}")

    # Macronutrients
    macros = analysis.get("macronutrients", {})
    print(f"\n🧬 DETAILED MACRONUTRIENTS:")
    print("-" * 35)
    print(f"Protein:       {macros.get('protein', 'N/A')}g")
    print(f"Carbohydrates: {macros.get('carbohydrates', 'N/A')}g")
    print(f"Fats:          {macros.get('fats', 'N/A')}g")
    print(f"Fiber:         {macros.get('fiber', 'N/A')}g")
    print(f"Sugar:         {macros.get('sugar', 'N/A')}g")

    # Health assessment
    health_assessment = analysis.get('health_assessment', 'N/A')
    print(f"\n🏥 PROFESSIONAL HEALTH ASSESSMENT:")
    print("-" * 40)
    print(f"{health_assessment}")

    # Dietary considerations
    dietary_flags = analysis.get('dietary_considerations', [])
    if dietary_flags:
        print(f"\n🥗 DIETARY CONSIDERATIONS:")
        print("-" * 30)
        for flag in dietary_flags:
            print(f"• {flag}")

    # Analysis confidence and notes
    overall_confidence = analysis.get('analysis_confidence', '')
    if overall_confidence:
        conf_emoji = {"High": "🟢", "Medium": "🟡", "Low": "🔴"}.get(overall_confidence, "")
        print(f"\n📊 Overall Confidence: {conf_emoji} {overall_confidence}")

    estimation_notes = analysis.get('estimation_notes', [])
    if estimation_notes:
        print(f"\n📝 ESTIMATION NOTES:")
        print("-" * 25)
        for note in estimation_notes:
            print(f"• {note}")

def display_comparison_summary(gemini_result: dict, openai_result: dict):
    """
    Display a comparison summary between Gemini and OpenAI results.
    
    Args:
        gemini_result (dict): Gemini analysis results
        openai_result (dict): OpenAI analysis results
    """
    print(f"\n{'='*70}")
    print(f"                    COMPARISON SUMMARY")
    print(f"{'='*70}")

    if "error" in gemini_result and "error" in openai_result:
        print("❌ Both services encountered errors. No comparison available.")
        return
    elif "error" in gemini_result:
        print("⚠️ Gemini encountered an error. Only OpenAI results available.")
        return
    elif "error" in openai_result:
        print("⚠️ OpenAI encountered an error. Only Gemini results available.")
        return

    # Compare key metrics
    g_calories = gemini_result.get('total_calories', 0)
    o_calories = openai_result.get('total_calories', 0)
    
    g_confidence = gemini_result.get('analysis_confidence', 'Unknown')
    o_confidence = openai_result.get('analysis_confidence', 'Unknown')
    
    g_quality = gemini_result.get('nutritional_quality_score', 0)
    o_quality = openai_result.get('nutritional_quality_score', 0)

    print(f"\n📊 KEY METRIC COMPARISON:")
    print("-" * 35)
    print(f"                    Gemini    OpenAI    Difference")
    print(f"Total Calories:     {g_calories:<8}  {o_calories:<8}  {abs(g_calories - o_calories) if isinstance(g_calories, (int, float)) and isinstance(o_calories, (int, float)) else 'N/A'}")
    print(f"Quality Score:      {g_quality:<8}  {o_quality:<8}  {abs(g_quality - o_quality) if isinstance(g_quality, (int, float)) and isinstance(o_quality, (int, float)) else 'N/A'}")
    print(f"Confidence:         {g_confidence:<8}  {o_confidence}")

    # Food items comparison
    g_items = len(gemini_result.get('food_items', []))
    o_items = len(openai_result.get('food_items', []))
    
    print(f"\n🍽️ FOOD ITEMS IDENTIFIED:")
    print(f"Gemini: {g_items} items")
    print(f"OpenAI: {o_items} items")

    # Recommendation
    print(f"\n💡 RECOMMENDATION:")
    print("-" * 20)
    
    if isinstance(g_calories, (int, float)) and isinstance(o_calories, (int, float)):
        calorie_diff_pct = abs(g_calories - o_calories) / ((g_calories + o_calories) / 2) * 100
        if calorie_diff_pct < 10:
            print("✅ Both services show similar calorie estimates (< 10% difference).")
            print("   High confidence in the nutritional assessment.")
        elif calorie_diff_pct < 25:
            print("⚠️ Moderate difference in calorie estimates (10-25% difference).")
            print("   Consider the average or service with higher confidence.")
        else:
            print("🔴 Significant difference in estimates (> 25% difference).")
            print("   Recommend manual review or additional analysis.")
    
    print("\n📋 For best accuracy, consider:")
    print("• Taking the average of both estimates")
    print("• Weighing results by confidence scores")
    print("• Using the more detailed analysis for decision-making")

def save_results(gemini_result: dict, openai_result: dict, image_path: str):
    """Save analysis results to JSON files."""
    try:
        timestamp = str(int(time.time()))
        
        # Combined results
        combined_results = {
            "image_analyzed": os.path.basename(image_path),
            "timestamp": timestamp,
            "gemini_analysis": gemini_result,
            "openai_analysis": openai_result
        }
        
        output_file = f"meal_analysis_comparison_{timestamp}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(combined_results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Complete analysis saved to: {output_file}")
        return output_file
        
    except Exception as e:
        print(f"\n❌ Could not save results: {e}")
        return None

# --- Main Application ---
if __name__ == "__main__":
    # Test image path - update this to your actual meal photo
    test_image_path = "/Users/pratimmukherjee/Desktop/WhatsApp Image 2025-08-06 at 3.25.14 PM.jpeg"
    
    if not os.path.exists(test_image_path):
        print(f"❌ Error: Could not find image at '{test_image_path}'")
        exit(1)

    print(f"\n🔍 Starting dual-API meal analysis...")
    print(f"📷 Image: {test_image_path}")
    print(f"⏰ Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # Analyze with both APIs
    gemini_result = analyze_meal_photo_gemini(test_image_path)
    openai_result = analyze_meal_photo_openai(test_image_path)

    # Display individual results
    display_single_analysis("GEMINI", gemini_result, 1)
    display_single_analysis("OPENAI", openai_result, 2)

    # Display comparison
    display_comparison_summary(gemini_result, openai_result)

    # Save results
    save_results(gemini_result, openai_result, test_image_path)

    print(f"\n🎉 Analysis complete! Check the saved JSON file for detailed results.")