import { useState, type FormEvent } from 'react';
import { LoaderCircle, Save } from 'lucide-react';
import Modal from './Modal';
import { useRecipes } from '../context/RecipeContext';
import { errorMessage } from '../lib/helpers';
import type { Recipe, IngredientItem } from '../types/models';

interface RecipeFormProps {
  bookId: string;
  recipe?: Recipe | null;
  onClose: () => void;
  onSaved: (recipeId: string) => void;
}
interface RecipeFormState {
  title: string; description: string; category: string;
  prepMinutes: number; cookMinutes: number; servings: number;
  imageUrl: string; subtitle: string; notes: string;
}
const CATEGORIES = ['Breakfast', 'Lunch', 'Dinner', 'Dessert', 'Snack', 'Drink', 'Other'];

export default function RecipeForm({ bookId, recipe = null, onClose, onSaved }: RecipeFormProps) {
  const [values, setValues] = useState<RecipeFormState>({
    title: recipe?.title || '', description: recipe?.description || '',
    category: recipe?.category || 'Dinner', prepMinutes: recipe?.prepMinutes ?? 10,
    cookMinutes: recipe?.cookMinutes ?? 20, servings: recipe?.servings ?? 2,
    imageUrl: recipe?.imageUrl || '',
    subtitle: recipe?.subtitle || '', notes: recipe?.notes || '',
  });
  const [items, setItems] = useState<IngredientItem[]>(recipe?.ingredientItems || recipe?.ingredients.map(name => ({quantity:'', unit:'', name})) || [{quantity:'',unit:'',name:''}]);
  const [steps, setSteps] = useState<string[]>(recipe?.instructions || ['']);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const { createRecipe, updateRecipe } = useRecipes();
  const update = <K extends keyof RecipeFormState>(key: K, value: RecipeFormState[K]) => setValues(previous => ({ ...previous, [key]: value }));

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const ingredientItems = items.filter(i => i.name.trim());
    const ingredients = ingredientItems.map(i => [i.quantity,i.unit,i.name].filter(Boolean).join(' '));
    const instructions = steps.map(s => s.trim()).filter(Boolean);
    if (!ingredients.length || !instructions.length) { setError('Add at least one ingredient and one instruction.'); return; }
    setBusy(true); setError('');
    try {
      const payload = { ...values, ingredients, ingredientItems, instructions, bookId, isFavorite: recipe?.isFavorite ?? false };
      if (recipe) {
        await updateRecipe(recipe.id, payload);
        onSaved(recipe.id);
      } else {
        const created = await createRecipe(payload);
        onSaved(created.id);
      }
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  };

  return <Modal title={recipe ? 'Edit recipe' : 'Add a new recipe'} subtitle="Write it once, make it forever. Every detail can be updated later." onClose={onClose} wide>
    <form className="form-stack" onSubmit={submit}>
      <div className="field"><label htmlFor="recipe-title">Recipe name <span>*</span></label><input id="recipe-title" autoFocus required maxLength={100} value={values.title} onChange={e => update('title', e.target.value)} placeholder="e.g. Mom's chicken adobo"/></div>
      <div className="field"><label htmlFor="recipe-description">Short description</label><textarea id="recipe-description" rows={2} value={values.description} onChange={e => update('description', e.target.value)} placeholder="What makes this recipe special?"/></div>
      <div className="form-grid form-grid--four">
        <div className="field"><label htmlFor="recipe-category">Category</label><select id="recipe-category" value={values.category} onChange={e => update('category', e.target.value)}>{CATEGORIES.map(c => <option key={c}>{c}</option>)}</select></div>
        <div className="field"><label htmlFor="recipe-prep">Prep (min)</label><input id="recipe-prep" type="number" min="0" max="9999" value={values.prepMinutes} onChange={e => update('prepMinutes', Number(e.target.value))} /></div>
        <div className="field"><label htmlFor="recipe-cook">Cook (min)</label><input id="recipe-cook" type="number" min="0" max="9999" value={values.cookMinutes} onChange={e => update('cookMinutes', Number(e.target.value))}/></div>
        <div className="field"><label htmlFor="recipe-servings">Servings</label><input id="recipe-servings" type="number" min="1" max="1000" value={values.servings} onChange={e => update('servings', Number(e.target.value))}/></div>
      </div>
      <div className="field"><label htmlFor="recipe-image">Photo URL (optional)</label><input id="recipe-image" type="url" value={values.imageUrl} onChange={e => update('imageUrl', e.target.value)} placeholder="https://..."/><small>Use an existing image URL. Direct uploads are planned.</small></div>
      <div className="field"><label htmlFor="subtitle">Subtitle</label><input id="subtitle" value={values.subtitle} maxLength={200} onChange={e=>update('subtitle',e.target.value)}/></div>
      <div className="field"><h3>Ingredients</h3><small>Enter fractions, ranges, or “to taste” in the quantity field.</small>
        {items.map((item,i)=><div className="ingredient-editor-row" key={i}>
          {(['quantity','unit','name'] as const).map(k=><input key={k} aria-label={`Ingredient ${i+1} ${k}`} placeholder={k==='name'?'Ingredient':k==='unit'?'Unit':'Qty'} value={item[k]} onChange={e=>setItems(old=>old.map((x,j)=>j===i?{...x,[k]:e.target.value}:x))}/>)}
          <button type="button" className="button button--outline" aria-label={`Remove ingredient ${i+1}`} onClick={()=>setItems(old=>old.filter((_,j)=>i!==j))}>×</button>
        </div>)}
        <button type="button" className="button button--outline" onClick={()=>setItems(old=>[...old,{quantity:'',unit:'',name:''}])}>+ Add ingredient</button>
      </div>
      <div className="field"><h3>Instructions</h3>{steps.map((step,i)=><div className="step-editor-row" key={i}><label htmlFor={`step-${i}`}>Step {i+1}</label><textarea id={`step-${i}`} rows={3} value={step} onChange={e=>setSteps(old=>old.map((x,j)=>j===i?e.target.value:x))}/><button type="button" className="button button--outline" onClick={()=>setSteps(old=>old.filter((_,j)=>i!==j))}>Remove</button></div>)}
        <button type="button" className="button button--outline" onClick={()=>setSteps(old=>[...old,''])}>+ Add step</button>
      </div>
      <div className="field"><label htmlFor="notes">Cooking notes</label><textarea id="notes" rows={3} value={values.notes} onChange={e=>update('notes',e.target.value)}/></div>
      {error && <p role="alert" className="form-error">{error}</p>}
      <button className="button button--primary button--full" disabled={busy}>{busy ? <LoaderCircle size={18} className="spin"/> : <Save size={18}/>} {recipe ? 'Save changes' : 'Save recipe'}</button>
    </form>
  </Modal>;
}
